# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The use cases of the sessions: the contract over where they are kept."""
from __future__ import annotations

import builtins
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime, timezone

from wildintel_zooniverse.shared.media import MediaId
from wildintel_zooniverse.modules.sessions.domain.records import Manifest
from wildintel_zooniverse.shared.documents import Document
from wildintel_zooniverse.modules.sessions.domain import session as rules
from wildintel_zooniverse.modules.sessions.domain.ports import KeptSessions, SessionMissing, SessionsService


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class SessionsUseCases(SessionsService):
    def __init__(self, kept: KeptSessions, now: Callable[[], datetime] = _utc_now) -> None:
        self._kept, self._now = kept, now

    def save_selection(self, task_id: str | None, *, task: str, source_type: str, selection: Mapping[str, object]) -> Manifest:
        task_id = task_id or rules.new_task_id()
        self._check_id(task_id)
        manifest = rules.selected(self._kept.read(task_id), task_id=task_id, task=task, source_type=source_type,
                                  selection=selection, now=self.now())
        self._kept.write(task_id, manifest)
        return manifest

    def save_criteria(self, task_id: str, criteria: Mapping[str, object]) -> Manifest:
        return self._change(task_id, lambda _: {"phase": "filtered", "criteria": criteria})

    def save_destination(self, task_id: str, destination: Mapping[str, object]) -> Manifest:
        return self._change(task_id, lambda _: {"phase": "destination", "destination": destination})

    def save_media_lists(self, task_id: str, *, include: list[int] | None, exclude: list[int]) -> Manifest:
        return self._change(task_id, lambda _: {"media_lists": rules.media_lists(include, exclude)})

    def save_dry_run(self, task_id: str, result: Mapping[str, object]) -> Manifest:
        return self._change(task_id, lambda _: {"last_dry_run": result})

    def save_upload(self, task_id: str, upload: Mapping[str, object], *, done: bool = False) -> Manifest:
        return self._change(task_id, lambda existing: {
            "phase": rules.DONE if done else "uploading", "upload": {**(existing.get("upload") or {}), **upload},
        })

    def record_uploaded(self, task_id: str, *, media_id: MediaId, subject_id: str) -> None:
        self._check_id(task_id)
        self._kept.add_uploaded(task_id, {"media_id": media_id, "subject_id": subject_id, "at": self.now()})

    def uploaded(self, task_id: str) -> set[MediaId]:
        if not rules.is_task_id(task_id):
            return set()
        # kept as written: a number of Trapper's, or the text of a Camtrap DP package
        return {media_id for record in self._kept.uploaded(task_id) if isinstance(media_id := record.get("media_id"), (int, str))}

    def read(self, task_id: str) -> Manifest | None:
        return self._kept.read(task_id) if rules.is_task_id(task_id) else None

    def list(self) -> builtins.list[Manifest]:
        unfinished = []
        for task_id in self._kept.ids():
            manifest = self.read(task_id)
            if manifest is None:
                continue
            if manifest.get("phase") == rules.DONE:
                self._kept.remove(task_id)
                continue
            unfinished.append(manifest)
        return rules.newest_first(unfinished)

    def discard(self, task_id: str) -> None:
        if rules.is_task_id(task_id):
            self._kept.remove(task_id)

    def cached_deployment(self, task_id: str, deployment_pk: int) -> builtins.list[Document] | None:
        return self._kept.read_cache(task_id, deployment_pk) if rules.is_task_id(task_id) else None

    def cache_deployment(self, task_id: str, deployment_pk: int, images: Sequence[Mapping[str, object]]) -> None:
        self._check_id(task_id)
        self._kept.write_cache(task_id, deployment_pk, images)

    def now(self) -> str:
        return self._now().isoformat()

    def _change(self, task_id: str, sections: Callable[[Manifest], Mapping[str, object]]) -> Manifest:
        existing = self.read(task_id)
        if existing is None:
            raise SessionMissing(f"Session {task_id} not found.")
        manifest = rules.changed(existing, self.now(), sections(existing))
        self._kept.write(task_id, manifest)
        return manifest

    @staticmethod
    def _check_id(task_id: str) -> None:
        if not rules.is_task_id(task_id):
            raise SessionMissing(f"Session {task_id} not found.")
