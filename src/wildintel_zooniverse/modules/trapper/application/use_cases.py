# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The use cases of Trapper: navigating it, choosing the images of an upload and importing the observations."""
from __future__ import annotations

import builtins
import logging
import time
from collections.abc import Callable, Generator, Iterator
from pathlib import Path
from typing import TypeVar, cast

from wildintel_zooniverse.modules.trapper.domain.records import CachedImage, ClassificationProject, CollectionInfo, ConnectionDefaults, ConnectionTest, DeploymentInfo, ImportEvent, ResearchProject
from wildintel_zooniverse.shared.sampling import DeploymentSummary, UploadCriteria
from wildintel_zooniverse.modules.trapper.domain.errors import ImportTimedOut
from wildintel_zooniverse.modules.trapper.domain.selection import TrapperSelection
from wildintel_zooniverse.modules.trapper.domain import cached_images, imports
from wildintel_zooniverse.shared import sampling
from wildintel_zooniverse.modules.trapper.domain.ports import (
    ImportFiles, TrapperConnection, TrapperServer, TrapperService,
)
from wildintel_zooniverse.modules.sessions.domain.ports import SessionsService
from wildintel_zooniverse.modules.settings.domain.ports import SettingsService
from wildintel_zooniverse.shared.logging_setup import debugging

logger = logging.getLogger(__name__)

Item = TypeVar("Item")


class TrapperUseCases(TrapperService):
    def __init__(self, server: TrapperServer, files: ImportFiles, settings: SettingsService, sessions: SessionsService) -> None:
        self._server, self._files, self._settings, self._sessions = server, files, settings, sessions

    def connection_defaults(self) -> ConnectionDefaults:
        trapper = self._settings.load().TRAPPER
        return {"base_url": trapper.base_url, "user_name": trapper.user_name, "has_password": bool(trapper.user_password)}

    def resolve_credentials(self, url: str | None, username: str | None, password: str | None) -> tuple[str, str, str]:
        trapper = self._settings.load().TRAPPER
        resolved = (url or trapper.base_url, username or trapper.user_name, password or trapper.user_password)
        missing = [name for name, value in zip(("URL", "username", "password"), resolved) if not value]
        if missing:
            raise ValueError(f"Missing Trapper {', '.join(missing)} — provide it, or save it in the configuration first.")
        return resolved  # type: ignore[return-value]

    def save_credentials(self, url: str, username: str, password: str) -> None:
        settings = self._settings.load_saved()
        settings.TRAPPER.base_url = url
        settings.TRAPPER.user_name = username
        settings.TRAPPER.user_password = password
        self._settings.save(settings)

    def test_connection(self, url: str, username: str, password: str) -> ConnectionTest:
        return {"ok": True, "research_projects_count": self._server.connect(url, username, password).count_research_projects()}

    def list_research_projects(self, url: str, username: str, password: str) -> builtins.list[ResearchProject]:
        return _by(self._server.connect(url, username, password).research_projects(), lambda p: p["name"])

    def list_classification_projects(self, url: str, username: str, password: str, research_project_pk: int) -> builtins.list[ClassificationProject]:
        return _by(self._server.connect(url, username, password).classification_projects(research_project_pk), lambda p: p["name"])

    def list_collections(self, url: str, username: str, password: str, classification_project_pk: int) -> builtins.list[CollectionInfo]:
        return _by(self._server.connect(url, username, password).collections(classification_project_pk), lambda c: c["name"])

    def list_deployments(self, url: str, username: str, password: str, research_project_pk: int, collection_pk: int) -> builtins.list[DeploymentInfo]:
        return _by(self._server.connect(url, username, password).deployments(research_project_pk, collection_pk), lambda d: d["deployment_id"])

    def _open(self, url: str, username: str, password: str, selection: TrapperSelection) -> tuple[TrapperConnection, int, int]:
        """The connection, the classification project and its link with the collection."""
        connection = self._server.connect(url, username, password)
        project_pk, collection_pk = selection.classification_project.pk, selection.collection.pk
        link_pk = connection.collection_link(project_pk, collection_pk)
        if link_pk is None:
            raise ValueError(f"Collection {collection_pk} is not in classification project {project_pk}.")
        return connection, project_pk, link_pk

    def _images(self, connection: TrapperConnection, project_pk: int, link_pk: int, deployment_pk: int,
                task_id: str | None) -> builtins.list[sampling.Candidate]:
        """A deployment's images, through the session's cache when there is a session: they don't change while the
        criteria are tweaked and previewed again, or between the Filters step and the upload."""
        if task_id:
            cached = self._sessions.cached_deployment(task_id, deployment_pk)
            if cached is not None:
                logger.debug("Deployment %s: %d images from this session's cache", deployment_pk, len(cached))
                return [cached_images.from_data(cast(CachedImage, c)) for c in cached]
        started = time.monotonic()
        images = connection.images(project_pk, link_pk, deployment_pk)
        logger.debug("Deployment %s: %d images fetched from Trapper in %.1f s",
                     deployment_pk, len(images), time.monotonic() - started)
        if task_id:
            self._sessions.cache_deployment(task_id, deployment_pk, [cached_images.to_data(c) for c in images])
        return images

    def selections_stream(
        self, url: str, username: str, password: str, selection: TrapperSelection, criteria: UploadCriteria,
        *, detail: bool = False, task_id: str | None = None,
    ) -> Iterator[sampling.DeploymentSelection]:
        connection, project_pk, link_pk = self._open(url, username, password, selection)

        def selections() -> Iterator[sampling.DeploymentSelection]:
            for d in selection.deployments:
                images = self._images(connection, project_pk, link_pk, d.pk, task_id)
                chosen = sampling.select_deployment(d.deployment_id, images, criteria, detail=detail)
                logger.debug("Deployment %s: %s", d.deployment_id, chosen.summary())
                yield chosen

        return selections()

    def preview_stream(
        self, url: str, username: str, password: str, selection: TrapperSelection, criteria: UploadCriteria,
        *, detail: bool = False, task_id: str | None = None,
    ) -> Generator[DeploymentSummary, None, None]:
        selections = self.selections_stream(url, username, password, selection, criteria, detail=detail, task_id=task_id)

        def summaries() -> Generator[DeploymentSummary, None, None]:
            for s in selections:
                summary = s.summary()
                if detail:
                    summary["sequence_detail"] = [d.to_dict() for d in s.sequences_detail or []]
                yield summary

        return summaries()

    def media_index_stream(self, url: str, username: str, password: str, selection: TrapperSelection) -> Iterator[tuple[str, dict[int, str]]]:
        connection, project_pk, link_pk = self._open(url, username, password, selection)

        def index() -> Iterator[tuple[str, dict[int, str]]]:
            for d in selection.deployments:
                names = connection.media_names(project_pk, link_pk, d.pk)
                logger.debug("Deployment %s: %d media names fetched from Trapper", d.deployment_id, len(names))
                yield d.deployment_id, names

        return index()

    def observation_index_stream(self, url: str, username: str, password: str, selection: TrapperSelection) -> Iterator[tuple[str, dict[int, builtins.list[int]]]]:
        connection, project_pk, link_pk = self._open(url, username, password, selection)

        def index() -> Iterator[tuple[str, dict[int, builtins.list[int]]]]:
            for d in selection.deployments:
                by_media = connection.observation_ids(project_pk, link_pk, d.pk)
                logger.debug("Deployment %s: observations of %d media fetched from Trapper", d.deployment_id, len(by_media))
                yield d.deployment_id, by_media

        return index()

    def check_files(self, paths: builtins.list[str]) -> builtins.list[Path]:
        files = [Path(p).expanduser() for p in paths]
        for f in files:
            if not self._files.is_csv(f):
                raise ValueError(f"Not a CSV file: {f}")
        return files

    @staticmethod
    def _catalog(connection: TrapperConnection) -> set[str] | None:
        """Trapper's species — None if they can't be read: the check is then skipped."""
        try:
            names = connection.species()
        except Exception as exc:
            logger.warning("Couldn't read Trapper's species catalog, not checking the CSVs' species: %s", exc)
            return None
        return names or None

    def import_stream(
        self, trapper: tuple[str, str, str], classification_project_id: int, files: builtins.list[Path], *, approve: bool = False,
    ) -> Generator[ImportEvent, None, None]:
        timeout = self._settings.load().ZOONIVERSE.export_import_timeout
        connection = self._server.connect(*trapper, timeout=timeout)
        # Connection and access to the project, up front — one light query.
        connection.check_project(classification_project_id)
        logger.info("Importing %d CSV file(s) into Trapper classification project %s (approve=%s)",
                    len(files), classification_project_id, approve)

        def events() -> Generator[ImportEvent, None, None]:
            imported = failed = 0
            catalog = self._catalog(connection)
            for index, path in enumerate(files, start=1):
                yield {"type": "file", "path": str(path), "index": index, "total": len(files)}
                unknown = imports.unknown_species(self._files.scientific_names(path), catalog) if catalog else None
                if unknown:
                    failed += 1
                    detail = ("Not imported: species missing from Trapper's catalog — "
                              + ", ".join(f"{name} ({n} rows)" for name, n in unknown.most_common()))
                    logger.warning("%s not imported into Trapper: %s", path.name, detail)
                    yield {"type": "failed", "path": str(path), "detail": detail}
                    continue
                try:
                    message, task_id = connection.import_file(classification_project_id, path, approve=approve)
                except Exception as exc:
                    failed += 1
                    logger.warning("Importing %s into Trapper failed: %s", path.name, exc, exc_info=debugging())
                    detail = imports.timeout_detail(timeout) if isinstance(exc, ImportTimedOut) else imports.shortened(str(exc))
                    yield {"type": "failed", "path": str(path), "detail": detail}
                    continue
                imported += 1
                logger.info("%s imported into Trapper: %s%s", path.name, message or "ok",
                            f" (task {task_id})" if task_id else "")
                yield {"type": "imported", "path": str(path), "message": message, "task_id": task_id}
            logger.info("Trapper import finished: %d imported, %d failed", imported, failed)
            yield {"type": "done", "imported": imported, "failed": failed}

        return events()


def _by(items: builtins.list[Item], key: Callable[[Item], str]) -> builtins.list[Item]:
    return sorted(items, key=lambda item: key(item).lower())
