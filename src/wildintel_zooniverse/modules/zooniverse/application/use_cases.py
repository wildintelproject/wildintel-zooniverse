# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The use cases of the account, its projects and subjects."""
from __future__ import annotations

import builtins
import logging
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import TypeVar

from wildintel_zooniverse.modules.zooniverse.domain.records import Account, ClassificationsExport, ConnectionDefaults, ListedSubject, ProjectInfo, SubjectDetail, SubjectLookup, SubjectPageWithMedia, SubjectSetInfo, SubjectWithMedia, WorkflowInfo
from wildintel_zooniverse.modules.zooniverse.domain.ports import ZooniverseClient, ZooniverseServer, ZooniverseService
from wildintel_zooniverse.modules.zooniverse.domain.subjects import media_id_of
from wildintel_zooniverse.modules.settings.domain.ports import SettingsService

logger = logging.getLogger(__name__)

Named = TypeVar("Named", ProjectInfo, SubjectSetInfo, WorkflowInfo)

# Subjects per page of the Subjects utility.
PAGE_SIZE = 50


class ZooniverseUseCases(ZooniverseService):
    def __init__(self, server: ZooniverseServer, settings: SettingsService) -> None:
        self._server, self._settings = server, settings

    def connection_defaults(self) -> ConnectionDefaults:
        zoo = self._settings.load().ZOONIVERSE
        return {"user_name": zoo.user_name, "has_password": bool(zoo.user_password)}

    def resolve_credentials(self, username: str | None, password: str | None) -> tuple[str, str]:
        zoo = self._settings.load().ZOONIVERSE
        resolved = (username or zoo.user_name, password or zoo.user_password)
        missing = [name for name, value in zip(("username", "password"), resolved) if not value]
        if missing:
            raise ValueError(f"Missing Zooniverse {', '.join(missing)} — provide it, or save it in the configuration first.")
        return resolved  # type: ignore[return-value]

    def save_credentials(self, username: str, password: str) -> None:
        settings = self._settings.load_saved()
        settings.ZOONIVERSE.user_name = username
        settings.ZOONIVERSE.user_password = password
        self._settings.save(settings)

    def test_connection(self, username: str, password: str) -> Account:
        return self._server.test_connection(username, password)

    def list_projects(self, username: str, password: str) -> builtins.list[ProjectInfo]:
        return _by_name(self._server.list_projects(username, password))

    def list_subject_sets(self, username: str, password: str, project_id: int) -> builtins.list[SubjectSetInfo]:
        return _by_name(self._server.list_subject_sets(username, password, project_id))

    def list_workflows(self, username: str, password: str, project_id: int) -> builtins.list[WorkflowInfo]:
        return _by_name(self._server.list_workflows(username, password, project_id))

    def workflow_name(self, username: str, password: str, workflow_id: int) -> str:
        return self._server.workflow_name(username, password, workflow_id)

    def subject_set_info(self, username: str, password: str, subject_set_id: int) -> SubjectSetInfo:
        return self._server.subject_set_info(username, password, subject_set_id)

    def iter_subjects(self, username: str, password: str, subject_set_id: int) -> Iterator[ListedSubject]:
        return self._server.iter_subjects(username, password, subject_set_id)

    def classifications_export(self, username: str, password: str, workflow_id: int, *, strict: bool = False) -> ClassificationsExport | None:
        return self._server.classifications_export(username, password, workflow_id, strict=strict)

    def generate_classifications_export(self, username: str, password: str, workflow_id: int) -> None:
        self._server.generate_classifications_export(username, password, workflow_id)

    def new_client(self, username: str, password: str) -> ZooniverseClient:
        return self._server.new_client(username, password)

    def create_subject(self, client: ZooniverseClient, project_id: int, subject_set_id: int, path: Path, metadata: Mapping[str, object]) -> str:
        return self._server.create_subject(client, project_id, subject_set_id, path, metadata)

    def update_subject_metadata(self, client: ZooniverseClient, subject_id: int, changes: Mapping[str, object]) -> None:
        self._server.update_subject_metadata(client, subject_id, changes)

    def write_retryable(self, exc: BaseException) -> bool:
        return self._server.write_retryable(exc)

    def find_subject_set(self, username: str, password: str, project_id: int, name: str) -> SubjectSetInfo | None:
        return next((s for s in self._server.list_subject_sets(username, password, project_id) if s["display_name"] == name), None)

    def get_or_create_subject_set(self, username: str, password: str, project_id: int, name: str) -> tuple[int, bool]:
        existing = self.find_subject_set(username, password, project_id, name)
        if existing is not None:
            return existing["id"], True
        subject_set_id = self._server.create_subject_set(username, password, project_id, name)
        logger.info("Subject set %r created in project %s (#%s)", name, project_id, subject_set_id)
        return subject_set_id, False

    def lookup(self, zooniverse: tuple[str, str], subject_ids: list[int]) -> SubjectLookup:
        """The subjects found, and the ids that weren't (no such subject, or not
        visible to the user)."""
        found = [_with_media(s) for s in self._server.lookup_subjects(*zooniverse, subject_ids)]
        found_ids = {s["id"] for s in found}
        # In the order asked for — each id by its first appearance.
        order = {sid: i for i, sid in enumerate(dict.fromkeys(subject_ids))}
        return {
            "subjects": sorted(found, key=lambda s: order.get(s["id"], 0)),
            "not_found": [sid for sid in dict.fromkeys(subject_ids) if sid not in found_ids],
        }

    def page(self, zooniverse: tuple[str, str], subject_set_id: int, number: int) -> SubjectPageWithMedia:
        result = self._server.subject_set_page(*zooniverse, subject_set_id, number, PAGE_SIZE)
        return {**result, "subjects": [_with_media(s) for s in result["subjects"]], "page_size": PAGE_SIZE}


def _with_media(subject: SubjectDetail) -> SubjectWithMedia:
    return {**subject, "media_id": media_id_of(subject["metadata"])}


def _by_name(items: builtins.list[Named]) -> builtins.list[Named]:
    return sorted(items, key=lambda item: item["display_name"].lower())
