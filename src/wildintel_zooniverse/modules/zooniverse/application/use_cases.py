"""The use cases of the account, its projects and subjects."""
from __future__ import annotations

import builtins
import logging
from collections.abc import Iterator
from pathlib import Path

from wildintel_zooniverse.modules.zooniverse.domain.ports import ZooniverseClient, ZooniverseServer, ZooniverseService
from wildintel_zooniverse.modules.zooniverse.domain.subjects import media_id_of
from wildintel_zooniverse.modules.settings.domain.ports import SettingsService

logger = logging.getLogger(__name__)

# Subjects per page of the Subjects utility.
PAGE_SIZE = 50


class ZooniverseUseCases(ZooniverseService):
    def __init__(self, server: ZooniverseServer, settings: SettingsService) -> None:
        self._server, self._settings = server, settings

    def connection_defaults(self) -> dict:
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
        settings = self._settings.load()
        settings.ZOONIVERSE.user_name = username
        settings.ZOONIVERSE.user_password = password
        self._settings.save(settings)

    def test_connection(self, username: str, password: str) -> dict:
        return self._server.test_connection(username, password)

    def list_projects(self, username: str, password: str) -> builtins.list[dict]:
        return _by_name(self._server.list_projects(username, password))

    def list_subject_sets(self, username: str, password: str, project_id: int) -> builtins.list[dict]:
        return _by_name(self._server.list_subject_sets(username, password, project_id))

    def list_workflows(self, username: str, password: str, project_id: int) -> builtins.list[dict]:
        return _by_name(self._server.list_workflows(username, password, project_id))

    def workflow_name(self, username: str, password: str, workflow_id: int) -> str:
        return self._server.workflow_name(username, password, workflow_id)

    def subject_set_info(self, username: str, password: str, subject_set_id: int) -> dict:
        return self._server.subject_set_info(username, password, subject_set_id)

    def iter_subjects(self, username: str, password: str, subject_set_id: int) -> Iterator[dict]:
        return self._server.iter_subjects(username, password, subject_set_id)

    def classifications_export(self, username: str, password: str, workflow_id: int, *, strict: bool = False) -> dict | None:
        return self._server.classifications_export(username, password, workflow_id, strict=strict)

    def generate_classifications_export(self, username: str, password: str, workflow_id: int) -> None:
        self._server.generate_classifications_export(username, password, workflow_id)

    def new_client(self, username: str, password: str) -> ZooniverseClient:
        return self._server.new_client(username, password)

    def create_subject(self, client: ZooniverseClient, project_id: int, subject_set_id: int, path: Path, metadata: dict) -> str:
        return self._server.create_subject(client, project_id, subject_set_id, path, metadata)

    def update_subject_metadata(self, client: ZooniverseClient, subject_id: int, changes: dict) -> None:
        self._server.update_subject_metadata(client, subject_id, changes)

    def write_retryable(self, exc: BaseException) -> bool:
        return self._server.write_retryable(exc)

    def find_subject_set(self, username: str, password: str, project_id: int, name: str) -> dict | None:
        return next((s for s in self._server.list_subject_sets(username, password, project_id) if s["display_name"] == name), None)

    def get_or_create_subject_set(self, username: str, password: str, project_id: int, name: str) -> tuple[int, bool]:
        existing = self.find_subject_set(username, password, project_id, name)
        if existing is not None:
            return existing["id"], True
        subject_set_id = self._server.create_subject_set(username, password, project_id, name)
        logger.info("Subject set %r created in project %s (#%s)", name, project_id, subject_set_id)
        return subject_set_id, False

    def lookup(self, zooniverse: tuple[str, str], subject_ids: list[int]) -> dict:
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

    def page(self, zooniverse: tuple[str, str], subject_set_id: int, number: int) -> dict:
        result = self._server.subject_set_page(*zooniverse, subject_set_id, number, PAGE_SIZE)
        return {**result, "subjects": [_with_media(s) for s in result["subjects"]], "page_size": PAGE_SIZE}


def _with_media(subject: dict) -> dict:
    return {**subject, "media_id": media_id_of(subject["metadata"])}


def _by_name(items: builtins.list[dict]) -> builtins.list[dict]:
    return sorted(items, key=lambda item: item["display_name"].lower())
