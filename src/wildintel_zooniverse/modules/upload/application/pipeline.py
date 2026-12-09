# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Each image's download → upload → delete, and the transfer that only simulates it."""
from __future__ import annotations

import itertools
import logging
import queue
import threading
import time
from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from pathlib import Path
from typing import Literal

from wildintel_zooniverse.shared.media import MediaId
from wildintel_zooniverse.modules.upload.domain.records import ImageProgress
from wildintel_zooniverse.modules.trapper.domain.sampling import Candidate
from wildintel_zooniverse.modules.upload.domain.ports import Transfer
from wildintel_zooniverse.modules.upload.domain.run import TransferSettings
from wildintel_zooniverse.modules.upload.domain.subject import Naming
from wildintel_zooniverse.shared.logging_setup import debugging

logger = logging.getLogger(__name__)

# How long each simulated step of a dry run takes — so the files in flight can actually be seen go by.
DRY_RUN_STEP_DELAY = 1.0


class DryRunTransfer(Transfer):
    """Simulates both steps, each taking DRY_RUN_STEP_DELAY — only checks
    there's something to transfer."""

    def download(self, image: Candidate, path: Path) -> None:
        if not image.file_url:
            raise ValueError(f"Media {image.media_id} has no file URL to upload.")
        time.sleep(DRY_RUN_STEP_DELAY)

    def download_retryable(self, exc: BaseException) -> bool:
        return False  # nothing is asked of anyone

    def upload(self, path: Path, metadata: Mapping[str, object]) -> str | None:
        time.sleep(DRY_RUN_STEP_DELAY)
        return None

    def close(self) -> None:
        pass


def _discard(path: Path) -> None:
    """The file, and the folder made for it — whatever the disk says: this runs while an image is being given up."""
    with suppress(OSError):
        path.unlink(missing_ok=True)
    with suppress(OSError):
        path.parent.rmdir()


def image_event(image: Candidate, naming: Naming) -> ImageProgress:
    return {"type": "image", "media_id": image.media_id, "deployment_id": image.deployment_id,
            "file_name": naming.filename(image)}


def safe_image_event(image: Candidate, naming: Naming) -> ImageProgress:
    """image_event, which must always be made when an image ends: if its name is what fails, it goes by the one it has in Trapper."""
    try:
        return image_event(image, naming)
    except Exception:
        return {"type": "image", "media_id": image.media_id, "deployment_id": image.deployment_id,
                "file_name": image.file_name or str(image.media_id)}


def failed_event(image: Candidate, naming: Naming, step: Literal["download", "upload"], exc: BaseException) -> ImageProgress:
    """The last event of an image that failed."""
    return {**safe_image_event(image, naming), "status": "failed", "step": step, "detail": str(exc)}


class Pipeline:
    """Each image's download -> upload -> delete, on two thread pools: a
    download thread hands the file to the upload pool as soon as it's on
    disk, and goes on with the next download. Each submitted image ends up
    as exactly one "image" event in `events` — unless the run is stopped
    first — after a "step" event as each of its steps starts.

    At most download_workers + upload_workers files are on disk at once: a
    download waits for a free slot, so downloads outpacing uploads never
    pile files up.

    close() stops it: images not started are dropped, retries still waiting
    give up, and the images in flight finish — recorded if uploaded."""

    def __init__(
        self, transfer: Transfer, settings: TransferSettings, workdir: Path, naming: Naming,
        upload_retryable: Callable[[BaseException], bool], on_uploaded: Callable[[MediaId, str], None] | None = None,
    ):
        self._transfer = transfer
        self._settings = settings
        self._workdir = workdir
        self._naming = naming
        self._submitted = itertools.count()
        self._upload_retryable = upload_retryable
        self._on_uploaded = on_uploaded
        self._cancel = threading.Event()
        self._slots = threading.Semaphore(settings.download_workers + settings.upload_workers)
        self._downloads = ThreadPoolExecutor(settings.download_workers, thread_name_prefix="download")
        self._uploads = ThreadPoolExecutor(settings.upload_workers, thread_name_prefix="upload")
        self.events: queue.Queue[ImageProgress] = queue.Queue()

    def submit(self, image: Candidate) -> None:
        self._downloads.submit(self._download, image)

    def close(self) -> None:
        self._cancel.set()
        # Downloads first: one finishing now still hands its file over.
        self._downloads.shutdown(wait=True, cancel_futures=True)
        self._uploads.shutdown(wait=True, cancel_futures=True)

    def _download(self, image: Candidate) -> None:
        while not self._slots.acquire(timeout=0.5):
            if self._cancel.is_set():
                return
        # Whatever fails from here on — the folder, the name, the download — ends the image with a "failed" event and gives
        # its slot back: the run waits for one last event of each image submitted.
        folder: Path | None = None
        path: Path | None = None
        try:
            # a folder of its own: two images may be named alike
            folder = self._workdir / str(next(self._submitted))
            folder.mkdir()
            path = folder / self._naming.filename(image)
            self.events.put({**image_event(image, self._naming), "type": "step", "step": "download"})
            logger.debug("↓ media %s (%s) from %s", image.media_id, image.deployment_id, image.file_url)
            self._settings.download_retry.call(
                self._transfer.download, image, path, retry_if=self._transfer.download_retryable, cancel=self._cancel,
            )
            logger.debug("↓ media %s done%s", image.media_id,
                         f" ({path.stat().st_size} bytes)" if path.exists() else "")
            self._uploads.submit(self._upload, image, path)
        except Exception as exc:
            if path is not None:
                _discard(path)
            elif folder is not None:
                with suppress(OSError):
                    folder.rmdir()
            self._slots.release()
            if isinstance(exc, RuntimeError) and self._cancel.is_set():
                return  # the upload pool is shut down — the run was stopped
            logger.warning("Download of media %s failed: %s", image.media_id, exc, exc_info=debugging())
            self.events.put(failed_event(image, self._naming, "download", exc))

    def _upload(self, image: Candidate, path: Path) -> None:
        try:
            self.events.put({**image_event(image, self._naming), "type": "step", "step": "upload"})
            logger.debug("↑ media %s as %s", image.media_id, path.name)
            subject_id = self._settings.upload_retry.call(
                self._transfer.upload, path, self._naming.metadata(image),
                retry_if=self._upload_retryable, cancel=self._cancel,
            )
        except Exception as exc:
            logger.warning("Upload of media %s failed: %s", image.media_id, exc, exc_info=debugging())
            self.events.put(failed_event(image, self._naming, "upload", exc))
        else:
            logger.debug("↑ media %s done — subject %s", image.media_id, subject_id)
            event = {**safe_image_event(image, self._naming), "status": "uploaded", "subject_id": subject_id}
            # The image is in Zooniverse now. If keeping its subject id fails, that is not a failed upload: saying so would
            # have a resumed run upload it again, and the subject set would get it twice.
            if subject_id is not None and self._on_uploaded is not None:
                try:
                    self._on_uploaded(image.media_id, subject_id)
                except Exception as exc:
                    logger.error("Media %s is in Zooniverse as subject %s, but saving that failed: %s",
                                 image.media_id, subject_id, exc, exc_info=debugging())
                    event["detail"] = (f"Uploaded as subject {subject_id}, but it could not be saved in the session ({exc}): "
                                       "resuming would upload it again — skip the images the subject set already has.")
            self.events.put(event)  # type: ignore[arg-type]
        finally:
            _discard(path)
            self._slots.release()
