# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Downloading subject sets' images — wildintel-tools' download_ss.

Subject sets are done one after another, their subjects listed page by page while the first ones already download,
several at once (the Zooniverse settings' parallel transfers). Each image is named "{subject id}_{original name}", so a
file already there is skipped unless overwriting; it is written as ".part" and renamed once complete, so a stopped
download never leaves a truncated image behind."""
from __future__ import annotations

import logging
import queue
import threading
from collections import Counter
from collections.abc import Callable, Generator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from wildintel_zooniverse.modules.zooniverse.domain.records import DownloadEvent, ListedSubject, SubjectDownload
from wildintel_zooniverse.modules.zooniverse.domain.ports import (
    ImageDownloads, ImageSession, SubjectDownloadsService, ZooniverseService,
)
from wildintel_zooniverse.modules.zooniverse.domain.subjects import folder_name
from wildintel_zooniverse.modules.settings.domain.ports import SettingsService
from wildintel_zooniverse.shared.id_lists import IdLists
from wildintel_zooniverse.shared.logging_setup import debugging
from wildintel_zooniverse.shared.retry import RetryPolicy

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class DownloadSettings:
    workers: int
    retry: RetryPolicy


# Subjects submitted and not yet finished, for each worker, before the listing waits for them.
QUEUED_PER_WORKER = 4


class _Downloader:
    """Downloads subjects on a thread pool; each submitted one ends up as
    exactly one "subject" event in `events` (after a "step" event if it's
    actually downloaded) — unless stopped first."""

    def __init__(self, settings: DownloadSettings, overwrite: bool, images: ImageSession):
        self._settings = settings
        self._overwrite = overwrite
        self._cancel = threading.Event()
        self._images = images
        self._pool = ThreadPoolExecutor(settings.workers, thread_name_prefix="subject-download")
        self.events: queue.Queue[SubjectDownload] = queue.Queue()

    def submit(self, subject_set_id: int, subject: ListedSubject, folder: Path) -> None:
        self._pool.submit(self._download, subject_set_id, subject, folder)

    def close(self) -> None:
        self._cancel.set()
        self._pool.shutdown(wait=True, cancel_futures=True)

    def _download(self, subject_set_id: int, subject: ListedSubject, folder: Path) -> None:
        event: SubjectDownload = {"type": "subject", "subject_set_id": subject_set_id, "subject_id": subject["id"],
                 "file_name": subject["file_name"]}
        target = folder / subject["file_name"]
        if target.exists() and not self._overwrite:
            self.events.put({**event, "status": "existing"})
            return
        if not subject["url"]:
            self.events.put({**event, "status": "failed", "detail": "The subject has no image."})
            return
        self.events.put({**event, "type": "step"})
        part = target.with_name(target.name + ".part")
        try:
            self._settings.retry.call(self._images.fetch, subject["url"], part, retry_if=self._images.retryable, cancel=self._cancel)
            part.replace(target)
        except Exception as exc:
            part.unlink(missing_ok=True)
            logger.warning("Download of subject %s failed: %s", subject["id"], exc, exc_info=debugging())
            self.events.put({**event, "status": "failed", "detail": str(exc)})
        else:
            self.events.put({**event, "status": "downloaded"})


class SubjectDownloadUseCases(SubjectDownloadsService):
    def __init__(self, zooniverse: ZooniverseService, images: ImageDownloads, settings: SettingsService,
                 documents_dir: Callable[[], Path]) -> None:
        self._zooniverse, self._images, self._settings, self._documents_dir = zooniverse, images, settings, documents_dir

    def default_output_dir(self) -> Path:
        return self._documents_dir() / "downloads"

    def download_settings(self) -> DownloadSettings:
        zoo = self._settings.load().ZOONIVERSE
        return DownloadSettings(workers=zoo.upload_workers,
                                retry=RetryPolicy.from_delay(zoo.upload_attempts, zoo.upload_retry_delay))

    def download_stream(
        self, zooniverse: tuple[str, str], subject_set_ids: list[int], output_dir: Path, *, overwrite: bool = False,
        subjects: IdLists = IdLists(),
    ) -> Generator[DownloadEvent, None, None]:
        settings = self.download_settings()
        subject_sets = [self._zooniverse.subject_set_info(*zooniverse, ss_id) for ss_id in subject_set_ids]
        output_dir.mkdir(parents=True, exist_ok=True)
        logger.info("Downloading subject sets %s into %s (overwrite=%s, %d threads)",
                    subject_set_ids, output_dir, overwrite, settings.workers)

        def events() -> Generator[DownloadEvent, None, None]:
            counts: Counter[str] = Counter()
            pending = 0

            def settle(event: SubjectDownload) -> SubjectDownload:
                nonlocal pending
                if event["type"] == "subject":
                    counts[event["status"]] += 1
                    pending -= 1
                return event

            with self._images.session() as images:
                downloader = _Downloader(settings, overwrite, images)
                try:
                    for subject_set in subject_sets:
                        folder = output_dir / folder_name(subject_set)
                        folder.mkdir(exist_ok=True)
                        yield {
                            "type": "subject_set", "id": subject_set["id"], "name": subject_set["display_name"],
                            "total": subject_set["subjects_count"], "folder": str(folder),
                        }
                        for subject in self._zooniverse.iter_subjects(*zooniverse, subject_set["id"]):
                            if not subjects.keeps(subject["id"]):
                                counts["filtered_out"] += 1
                                yield {"type": "subject", "subject_set_id": subject_set["id"], "subject_id": subject["id"],
                                       "file_name": subject["file_name"], "status": "filtered_out"}
                                continue
                            # Not more waiting than the workers can use: the listing is faster than the downloads, and a
                            # subject set of a hundred thousand would otherwise be queued whole.
                            while pending >= settings.workers * QUEUED_PER_WORKER:
                                yield settle(downloader.events.get())
                            downloader.submit(subject_set["id"], subject, folder)
                            pending += 1
                            # What finished meanwhile, while the listing goes on.
                            while True:
                                try:
                                    yield settle(downloader.events.get_nowait())
                                except queue.Empty:
                                    break
                        # This subject set's last ones, before the next is listed.
                        while pending:
                            yield settle(downloader.events.get())
                finally:
                    downloader.close()
            logger.info("Subject set download finished: %s", dict(counts))
            yield {
                "type": "done", "downloaded": counts["downloaded"], "existing": counts["existing"],
                "failed": counts["failed"], "filtered_out": counts["filtered_out"], "output_dir": str(output_dir),
            }

        return events()
