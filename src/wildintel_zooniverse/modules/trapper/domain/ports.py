# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The contract of Trapper (TrapperService), what it refuses, and its ports: the server and the files to import."""
from __future__ import annotations

import builtins
from abc import ABC, abstractmethod
from collections import Counter
from collections.abc import Generator, Iterator
from pathlib import Path

from wildintel_zooniverse.modules.trapper.domain.records import ClassificationProject, CollectionInfo, ConnectionDefaults, ConnectionTest, DeploymentInfo, DeploymentSummary, ImportEvent, ResearchProject
from wildintel_zooniverse.modules.trapper.domain.selection import TrapperSelection, UploadCriteria
from wildintel_zooniverse.modules.trapper.domain.sampling import Candidate, DeploymentSelection


class TrapperService(ABC):
    """All that the module of Trapper offers. Every stream checks the connection and the collection right away, so those
    errors raise at the call; only the per-deployment work is deferred. Deployments are asked one at a time: a big
    collection times out in one request, and several at once make Trapper answer 500."""

    @abstractmethod
    def connection_defaults(self) -> ConnectionDefaults:
        """The saved server and user, and whether a password is saved."""

    @abstractmethod
    def resolve_credentials(self, url: str | None, username: str | None, password: str | None) -> tuple[str, str, str]:
        """What is given, or the saved one. Raises ValueError naming whatever is still missing."""

    @abstractmethod
    def save_credentials(self, url: str, username: str, password: str) -> None:
        """Saves them in the settings."""

    @abstractmethod
    def test_connection(self, url: str, username: str, password: str) -> ConnectionTest:
        """{"ok", "research_projects_count"}."""

    @abstractmethod
    def list_research_projects(self, url: str, username: str, password: str) -> builtins.list[ResearchProject]:
        """By name."""

    @abstractmethod
    def list_classification_projects(self, url: str, username: str, password: str, research_project_pk: int) -> builtins.list[ClassificationProject]:
        """Those of a research project, by name."""

    @abstractmethod
    def list_collections(self, url: str, username: str, password: str, classification_project_pk: int) -> builtins.list[CollectionInfo]:
        """Those of a classification project, by name."""

    @abstractmethod
    def list_deployments(self, url: str, username: str, password: str, research_project_pk: int, collection_pk: int) -> builtins.list[DeploymentInfo]:
        """The research project's deployments with images in the collection, each with how many it has there."""

    @abstractmethod
    def selections_stream(
        self, url: str, username: str, password: str, selection: TrapperSelection, criteria: UploadCriteria,
        *, detail: bool = False, task_id: str | None = None,
    ) -> Iterator[DeploymentSelection]:
        """The images the criteria keep of each chosen deployment. With task_id, each deployment's images are cached in
        that session, so Trapper is asked once per deployment."""

    @abstractmethod
    def preview_stream(
        self, url: str, username: str, password: str, selection: TrapperSelection, criteria: UploadCriteria,
        *, detail: bool = False, task_id: str | None = None,
    ) -> Generator[DeploymentSummary, None, None]:
        """How many images of each deployment the criteria keep; with detail, also its sequences."""

    @abstractmethod
    def media_index_stream(self, url: str, username: str, password: str, selection: TrapperSelection) -> Iterator[tuple[str, dict[int, str]]]:
        """Every image of each deployment, not only those an upload keeps: (deployment id, {media id: file name})."""

    @abstractmethod
    def observation_index_stream(self, url: str, username: str, password: str, selection: TrapperSelection) -> Iterator[tuple[str, dict[int, builtins.list[int]]]]:
        """Each deployment's observations: (deployment id, {media id: [observation _id]})."""

    @abstractmethod
    def check_files(self, paths: builtins.list[str]) -> builtins.list[Path]:
        """Raises ValueError for a path that isn't an existing .csv file."""

    @abstractmethod
    def import_stream(
        self, trapper: tuple[str, str, str], classification_project_id: int, files: builtins.list[Path], *, approve: bool = False,
    ) -> Generator[ImportEvent, None, None]:
        """Imports the files one after another, giving {"type": "file", "path", "index", "total"} as each starts,
        {"type": "imported", "path", "message", "task_id"} or {"type": "failed", "path", "detail"} — the next ones still
        go —, and {"type": "done", "imported", "failed"}."""


class TrapperConnection(ABC):
    """One account's connection to a Trapper server. A "link" is a classification project's own entry of a collection."""

    @abstractmethod
    def count_research_projects(self) -> int: ...

    @abstractmethod
    def research_projects(self) -> list[ResearchProject]: ...

    @abstractmethod
    def classification_projects(self, research_project_pk: int) -> list[ClassificationProject]: ...

    @abstractmethod
    def collections(self, classification_project_pk: int) -> list[CollectionInfo]: ...

    @abstractmethod
    def deployments(self, research_project_pk: int, collection_pk: int) -> list[DeploymentInfo]: ...

    @abstractmethod
    def collection_link(self, classification_project_pk: int, collection_pk: int) -> int | None:
        """The link's pk, or None if the collection is not in the project."""

    @abstractmethod
    def images(self, project_pk: int, link_pk: int, deployment_pk: int) -> list[Candidate]:
        """A deployment's images, each with its observation types."""

    @abstractmethod
    def media_names(self, project_pk: int, link_pk: int, deployment_pk: int) -> dict[int, str]: ...

    @abstractmethod
    def observation_ids(self, project_pk: int, link_pk: int, deployment_pk: int) -> dict[int, list[int]]: ...

    @abstractmethod
    def check_project(self, classification_project_pk: int) -> None:
        """Raises if the project can't be reached."""

    @abstractmethod
    def species(self) -> set[str]:
        """The latin names of Trapper's catalog."""

    @abstractmethod
    def import_file(self, classification_project_pk: int, path: Path, *, approve: bool) -> tuple[str | None, str | None]:
        """Its message and, when imported in the background, its task id. Raises ImportTimedOut."""


class TrapperServer(ABC):
    @abstractmethod
    def connect(self, url: str, username: str, password: str, timeout: int | None = None) -> TrapperConnection:
        """`timeout`: seconds to wait for each answer, if more than the usual are needed."""


class ImportFiles(ABC):
    @abstractmethod
    def is_csv(self, path: Path) -> bool:
        """Whether it is an existing .csv file."""

    @abstractmethod
    def scientific_names(self, path: Path) -> Counter:
        """The scientificName of its rows, with how many."""
