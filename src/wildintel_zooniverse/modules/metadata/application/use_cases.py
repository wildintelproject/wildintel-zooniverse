# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Update metadata of a Zooniverse subject set's subjects from Trapper —
wildintel-tools' update-metadata (TrapperZooniverseConnector.
update_subject_metadata), e.g. for subjects uploaded by older tools.

Each subject's Trapper media id is read from its metadata as everywhere in
the app (zooniverse's media_id_of), and its metadata is set to what an upload
would set today (see domain.changes) — only the fields that differ, the rest
of its metadata kept. Unlike wildintel-tools' own update, a media id recorded
only in origin is matched too.

Unlike wildintel-tools, the file name comes from the Trapper selection's
own media — one query per deployment (media_index_stream), not one per
subject.

A dry run goes through every subject and reports exactly what it would
change, without changing anything."""
from __future__ import annotations

import logging
import queue
import threading
from collections import Counter
from collections.abc import Generator, Mapping
from concurrent.futures import ThreadPoolExecutor

from wildintel_zooniverse.modules.metadata.domain.records import MetadataEvent, SubjectChanged, SubjectStatus
from wildintel_zooniverse.modules.metadata.domain.changes import UpdateSettings, changes_for, expected_metadata
from wildintel_zooniverse.modules.trapper.domain.selection import TrapperSource
from wildintel_zooniverse.modules.metadata.domain.ports import MetadataService
from wildintel_zooniverse.modules.settings.domain.ports import SettingsService
from wildintel_zooniverse.modules.trapper.domain.ports import TrapperService
from wildintel_zooniverse.modules.zooniverse.domain.ports import ZooniverseService
from wildintel_zooniverse.modules.zooniverse.domain.subjects import media_id_of
from wildintel_zooniverse.shared.id_lists import IdLists
from wildintel_zooniverse.shared.logging_setup import debugging
from wildintel_zooniverse.shared.retry import RetryPolicy

logger = logging.getLogger(__name__)


class _Updater:
    """Saves subjects' new metadata on a thread pool, each thread with a
    Zooniverse client of its own. Each submitted subject ends up as exactly
    one "subject" event in `events` — unless stopped first."""

    def __init__(self, zooniverse: ZooniverseService, credentials: tuple[str, str], settings: UpdateSettings):
        self._zooniverse = zooniverse
        self._credentials = credentials
        self._settings = settings
        self._local = threading.local()
        self._cancel = threading.Event()
        self._pool = ThreadPoolExecutor(settings.workers, thread_name_prefix="metadata")
        self.events: queue.Queue[SubjectChanged] = queue.Queue()

    def submit(self, event: SubjectChanged, changes: Mapping[str, object]) -> None:
        self._pool.submit(self._update, event, changes)

    def close(self) -> None:
        self._cancel.set()
        self._pool.shutdown(wait=True, cancel_futures=True)

    def _save(self, subject_id: int, changes: Mapping[str, object]) -> None:
        client = getattr(self._local, "client", None)
        if client is None:
            client = self._local.client = self._zooniverse.new_client(*self._credentials)
        self._zooniverse.update_subject_metadata(client, subject_id, changes)

    def _update(self, event: SubjectChanged, changes: Mapping[str, object]) -> None:
        try:
            self._settings.retry.call(self._save, event["subject_id"], changes, retry_if=self._zooniverse.write_retryable, cancel=self._cancel)
        except Exception as exc:
            logger.warning("Updating subject %s failed: %s", event["subject_id"], exc, exc_info=debugging())
            self.events.put({**event, "status": "failed", "detail": str(exc)})
        else:
            self.events.put({**event, "status": "updated"})


class MetadataUseCases(MetadataService):
    def __init__(self, zooniverse: ZooniverseService, trapper: TrapperService, settings: SettingsService) -> None:
        self._zooniverse, self._trapper, self._settings = zooniverse, trapper, settings

    def update_settings(self) -> UpdateSettings:
        zoo = self._settings.load().ZOONIVERSE
        return UpdateSettings(workers=zoo.upload_workers,
                              retry=RetryPolicy.from_delay(zoo.upload_attempts, zoo.upload_retry_delay))

    def update_stream(
        self, zooniverse: tuple[str, str], subject_set_id: int, trapper: TrapperSource, *, dry_run: bool,
        subjects: IdLists = IdLists(), settings: UpdateSettings | None = None,
    ) -> Generator[MetadataEvent, None, None]:
        settings = settings or self.update_settings()
        logger.info("%s of subject set %s from Trapper collection %s",
                    "Metadata dry run" if dry_run else "Metadata update", subject_set_id, trapper.selection.collection.pk)
        subject_set = self._zooniverse.subject_set_info(*zooniverse, subject_set_id)
        index_stream = self._trapper.media_index_stream(trapper.url, trapper.username, trapper.password, trapper.selection)

        def events() -> Generator[MetadataEvent, None, None]:
            yield {"type": "trapper", "total": len(trapper.selection.deployments)}
            media: dict[int, str] = {}
            for deployment_id, deployment_media in index_stream:
                media.update(deployment_media)
                yield {"type": "deployment", "deployment_id": deployment_id, "media": len(deployment_media)}

            yield {"type": "subjects", "id": subject_set["id"], "name": subject_set["display_name"],
                   "total": subject_set["subjects_count"]}
            counts: Counter[str] = Counter()
            updater = None if dry_run else _Updater(self._zooniverse, zooniverse, settings)
            pending = 0

            def settle(event: SubjectChanged) -> SubjectChanged:
                nonlocal pending
                counts[event["status"]] += 1
                pending -= 1
                return event

            try:
                for subject in self._zooniverse.iter_subjects(*zooniverse, subject_set_id):
                    if not subjects.keeps(subject["id"]):
                        counts["filtered_out"] += 1
                        yield {"type": "subject", "subject_id": subject["id"], "media_id": None, "changes": [],
                               "status": "filtered_out"}
                        continue
                    metadata = subject["metadata"]
                    media_id = media_id_of(metadata)
                    event: SubjectChanged = {"type": "subject", "subject_id": subject["id"], "media_id": media_id, "changes": []}
                    status: SubjectStatus | None
                    if media_id is None:
                        status = "unmatched"
                    elif media_id not in media:
                        status = "not_found"
                    else:
                        changes = changes_for(metadata, expected_metadata(trapper.url, media_id, media[media_id]))
                        event["changes"] = changes
                        if not changes:
                            status = "unchanged"
                        elif dry_run:
                            status = "would_update"
                        else:
                            assert updater is not None
                            updater.submit(event, {c["field"]: c["new"] for c in changes})
                            pending += 1
                            status = None
                    if status is not None:
                        counts[status] += 1
                        yield {**event, "status": status}
                    if updater is not None:
                        while True:
                            try:
                                yield settle(updater.events.get_nowait())
                            except queue.Empty:
                                break
                while pending and updater is not None:
                    yield settle(updater.events.get())
            finally:
                if updater is not None:
                    updater.close()

            logger.info("%s of subject set %s finished: %s",
                        "Metadata dry run" if dry_run else "Metadata update", subject_set_id, dict(counts))
            yield {
                "type": "done", "dry_run": dry_run,
                "unchanged": counts["unchanged"], "unmatched": counts["unmatched"], "not_found": counts["not_found"],
                "would_update": counts["would_update"], "updated": counts["updated"], "failed": counts["failed"],
                "filtered_out": counts["filtered_out"],
            }

        return events()
