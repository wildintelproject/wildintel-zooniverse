# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The upload of a session's images to Zooniverse — wildintel-tools' TrapperZooniverseConnector.upload_collection.

Deployment by deployment, in the selection's order: its images are fetched from Trapper and sampled (as the preview
does), then each kept image goes through its own download → upload → delete (see pipeline.Pipeline). Never "download
everything, then upload": only the images in flight are ever on disk, and whatever was uploaded before a failure stays
uploaded. A failure left after the last attempt fails that image alone. Each image uploaded is recorded in the session
right away, so running the upload again — after a Stop, a crash, or to retry failures — skips it.

A dry run goes through the same pipeline with DryRunTransfer: every read is real, but nothing is written to disk or to
Zooniverse, and nothing is recorded as uploaded."""
from __future__ import annotations

import logging
import tempfile
import time
from collections import Counter
from collections.abc import Generator, Iterator
from functools import partial
from pathlib import Path
from typing import Literal

from wildintel_zooniverse.modules.camtrapdp.domain.package import CamtrapSelection
from wildintel_zooniverse.modules.camtrapdp.domain.ports import CamtrapService
from wildintel_zooniverse.shared.sampling import DeploymentSelection
from wildintel_zooniverse.modules.upload.domain.subject import Naming, camtrap_filename, camtrap_media_id_of, camtrap_metadata, subject_metadata, zoo_filename
from wildintel_zooniverse.shared.media import MediaId
from wildintel_zooniverse.modules.upload.domain.records import UploadEvent
from wildintel_zooniverse.modules.sessions.domain.ports import SessionMissing, SessionsService
from wildintel_zooniverse.modules.settings.domain.ports import SettingsService
from wildintel_zooniverse.modules.trapper.domain.ports import TrapperService
from wildintel_zooniverse.modules.upload.application.pipeline import DryRunTransfer, Pipeline, image_event
from wildintel_zooniverse.modules.upload.domain.ports import SessionRuns, Transfer, Transfers, UploadService
from wildintel_zooniverse.modules.upload.domain.run import TransferSettings, UploadRun
from wildintel_zooniverse.modules.zooniverse.domain.ports import ZooniverseService
from wildintel_zooniverse.modules.zooniverse.domain.subjects import media_id_of
from wildintel_zooniverse.shared.id_lists import IdLists
from wildintel_zooniverse.shared.retry import RetryPolicy

logger = logging.getLogger(__name__)

# A "checking" event every this many subjects listed.
CHECK_PROGRESS_EVERY = 100


class UploadUseCases(UploadService):
    def __init__(
        self, trapper: TrapperService, zooniverse: ZooniverseService, sessions: SessionsService, settings: SettingsService,
        transfers: Transfers, session_runs: SessionRuns, camtrap: CamtrapService,
    ) -> None:
        self._trapper, self._zooniverse, self._sessions, self._settings = trapper, zooniverse, sessions, settings
        self._transfers, self._session_runs, self._camtrap = transfers, session_runs, camtrap

    def load_run(self, task_id: str) -> UploadRun:
        manifest = self._sessions.read(task_id)
        if manifest is None:
            raise SessionMissing(f"Session {task_id} not found.")
        if not manifest.get("destination"):
            raise ValueError("Choose the Zooniverse destination before uploading.")
        selection, criteria, destination = self._session_runs.read(manifest)
        return UploadRun(task_id, selection, criteria, destination, IdLists.from_manifest(manifest.get("media_lists")))

    def transfer_settings(self) -> TransferSettings:
        settings = self._settings.load()
        trapper, zoo = settings.TRAPPER, settings.ZOONIVERSE
        return TransferSettings(
            download_workers=trapper.download_workers,
            download_retry=RetryPolicy.from_delay(trapper.download_attempts, trapper.download_retry_delay),
            upload_workers=zoo.upload_workers,
            upload_retry=RetryPolicy.from_delay(zoo.upload_attempts, zoo.upload_retry_delay),
        )

    def run_stream(
        self, run: UploadRun, trapper: tuple[str, str, str] | None, zooniverse: tuple[str, str], *, dry_run: bool,
        skip_in_subject_set: bool = False, settings: TransferSettings | None = None,
    ) -> Generator[UploadEvent, None, None]:
        settings = settings or self.transfer_settings()
        destination = run.destination
        selections, naming, deployment_ids = self._source(run, trapper)
        local_files = isinstance(run.selection, CamtrapSelection)
        if dry_run:
            existing = self._zooniverse.find_subject_set(*zooniverse, destination.project.id, destination.subject_set_name)
            subject_set_id, exists = (existing["id"] if existing else None), existing is not None
            transfer: Transfer = DryRunTransfer()
        else:
            subject_set_id, exists = self._zooniverse.get_or_create_subject_set(
                *zooniverse, destination.project.id, destination.subject_set_name,
            )
            transfer = self._transfers.to_subject_set(zooniverse, destination.project.id, subject_set_id, local_files=local_files)
            self._sessions.save_upload(run.task_id, {
                "subject_set_id": subject_set_id, "started_at": self._sessions.now(), "finished_at": None,
            })
        already_uploaded = self._sessions.uploaded(run.task_id)
        if run.media_lists.include is not None or run.media_lists.exclude:
            logger.info("Media lists: %s whitelisted, %d blacklisted",
                        len(run.media_lists.include) if run.media_lists.include is not None else "no whitelist —",
                        len(run.media_lists.exclude))
        logger.info(
            "%s of session %s: %d deployments → project %s, subject set %r (%s) — %d already uploaded; "
            "%d download / %d upload threads",
            "Dry run" if dry_run else "Upload", run.task_id, len(deployment_ids), destination.project.id,
            destination.subject_set_name, f"#{subject_set_id}" if exists else "new", len(already_uploaded),
            settings.download_workers, settings.upload_workers,
        )
        def record(media_id: MediaId, subject_id: str) -> None:
            self._sessions.record_uploaded(run.task_id, media_id=media_id, subject_id=subject_id)

        def events() -> Generator[UploadEvent, None, None]:
            yield {
                "type": "start", "dry_run": dry_run,
                "subject_set": {"name": destination.subject_set_name, "id": subject_set_id, "exists": exists},
            }
            lists = run.media_lists
            in_subject_set: set[MediaId] = set()
            if skip_in_subject_set and exists and subject_set_id is not None:
                yield from self._list_subject_set_media(zooniverse, subject_set_id, in_subject_set, naming)
            counts: Counter[str] = Counter()
            with tempfile.TemporaryDirectory(prefix="wildintel-zooniverse-") as tmp:
                pipeline = Pipeline(transfer, settings, Path(tmp), naming, self._zooniverse.write_retryable,
                                    None if dry_run else record)
                try:
                    pending = iter(selections)
                    for deployment_id in deployment_ids:
                        yield {"type": "fetching", "deployment_id": deployment_id}
                        deployment = next(pending)
                        images = [c for c in deployment.selected if lists.keeps(c.media_id)]
                        filtered_out = len(deployment.selected) - len(images)
                        counts["filtered_out"] += filtered_out
                        yield {"type": "deployment", **deployment.summary(), "selected": len(images), "filtered_out": filtered_out}
                        submitted = 0
                        for image in images:
                            reason: Literal["session", "subject_set"] | None = (
                                "session" if image.media_id in already_uploaded
                                      else "subject_set" if image.media_id in in_subject_set else None)
                            if reason:
                                counts["skipped"] += 1
                                yield {**image_event(image, naming), "status": "skipped", "reason": reason}
                                continue
                            pipeline.submit(image)
                            submitted += 1
                        while submitted:
                            event = pipeline.events.get()
                            if event["type"] == "image":
                                counts[event["status"]] += 1
                                submitted -= 1
                            yield event
                finally:
                    pipeline.close()
                    transfer.close()

            totals = {"uploaded": counts["uploaded"], "skipped": counts["skipped"], "failed": counts["failed"],
                      "filtered_out": counts["filtered_out"]}
            result = {"finished_at": self._sessions.now(), **totals, "subject_set_id": subject_set_id}
            if dry_run:
                self._sessions.save_dry_run(run.task_id, result)
            else:
                self._sessions.save_upload(run.task_id, result, done=totals["failed"] == 0)
            logger.info("%s of session %s finished: %s", "Dry run" if dry_run else "Upload", run.task_id, totals)
            yield {"type": "done", "dry_run": dry_run, "uploaded": counts["uploaded"], "skipped": counts["skipped"],
                   "failed": counts["failed"], "filtered_out": counts["filtered_out"]}

        return events()

    def _source(self, run: UploadRun, trapper: tuple[str, str, str] | None) -> tuple[Iterator[DeploymentSelection], Naming, list[str]]:
        """What the run's source keeps of each deployment, how its images become subjects, and its deployments."""
        selection = run.selection
        if isinstance(selection, CamtrapSelection):
            chosen = self._camtrap.selections_stream(selection, run.criteria)
            media_license = self._camtrap.media_license(selection)
            naming = Naming(camtrap_filename, partial(camtrap_metadata, media_license=media_license), camtrap_media_id_of)
            return chosen, naming, list(selection.deployments)
        if trapper is None:
            raise ValueError("The upload of a Trapper selection needs its credentials.")
        chosen = self._trapper.selections_stream(*trapper, selection, run.criteria, task_id=run.task_id)
        naming = Naming(zoo_filename, partial(subject_metadata, trapper[0]), media_id_of)
        return chosen, naming, [d.deployment_id for d in selection.deployments]

    def _list_subject_set_media(self, zooniverse: tuple[str, str], subject_set_id: int, media: set[MediaId],
                                naming: Naming) -> Generator[UploadEvent, None, None]:
        """Fills `media` with the run's source's images already in the subject set —
        whoever uploaded them (wildintel-tools, another session…) — yielding
        progress: listing a subject set is slow, 100 subjects per request."""
        total = self._zooniverse.subject_set_info(*zooniverse, subject_set_id)["subjects_count"]
        logger.info("Listing subject set %s's %d subjects, to skip the images already in it", subject_set_id, total)
        started = time.monotonic()
        yield {"type": "checking", "done": 0, "total": total}
        done = 0
        for subject in self._zooniverse.iter_subjects(*zooniverse, subject_set_id):
            if (media_id := naming.media_id_of(subject["metadata"])) is not None:
                media.add(media_id)
            done += 1
            if done % CHECK_PROGRESS_EVERY == 0:
                yield {"type": "checking", "done": done, "total": total}
        logger.info("Subject set %s: %d subjects, %d Trapper images, listed in %.0f s",
                    subject_set_id, done, len(media), time.monotonic() - started)
        yield {"type": "checked", "subjects": done, "media": len(media)}
