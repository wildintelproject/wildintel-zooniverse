# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The contracts of Zooniverse (ZooniverseService, SubjectDownloadsService) and their ports."""
from __future__ import annotations

import builtins
from abc import ABC, abstractmethod
from collections.abc import Generator, Iterator, Mapping
from contextlib import AbstractContextManager
from pathlib import Path
from typing import Protocol

from wildintel_zooniverse.modules.zooniverse.domain.records import Account, ClassificationsExport, ConnectionDefaults, DownloadEvent, ListedSubject, ProjectInfo, SubjectDetail, SubjectLookup, SubjectPage, SubjectPageWithMedia, SubjectSetInfo, WorkflowInfo
from wildintel_zooniverse.shared.id_lists import IdLists


class ZooniverseClient(Protocol):
    """A logged-in client, which only the adapter looks inside."""

    def __enter__(self) -> object: ...

    def __exit__(self, *args: object) -> object: ...


class ZooniverseAccount(ABC):
    """What is asked of Zooniverse with an account's credentials."""

    @abstractmethod
    def test_connection(self, username: str, password: str) -> Account:
        """{"ok", "login", "display_name"}."""

    @abstractmethod
    def list_projects(self, username: str, password: str) -> builtins.list[ProjectInfo]:
        """Those the user owns or collaborates on."""

    @abstractmethod
    def list_subject_sets(self, username: str, password: str, project_id: int) -> builtins.list[SubjectSetInfo]:
        """The project's."""

    @abstractmethod
    def list_workflows(self, username: str, password: str, project_id: int) -> builtins.list[WorkflowInfo]:
        """The project's."""

    @abstractmethod
    def workflow_name(self, username: str, password: str, workflow_id: int) -> str:
        """Its name."""

    @abstractmethod
    def subject_set_info(self, username: str, password: str, subject_set_id: int) -> SubjectSetInfo:
        """{"id", "display_name", "subjects_count"}. Raises if there is none, or no access to it."""

    @abstractmethod
    def iter_subjects(self, username: str, password: str, subject_set_id: int) -> Iterator[ListedSubject]:
        """A subject set's subjects, page by page: {"id", "url", "file_name", "metadata"}."""

    @abstractmethod
    def classifications_export(self, username: str, password: str, workflow_id: int, *, strict: bool = False) -> ClassificationsExport | None:
        """The latest export — {"state", "pending", "updated_at", "file_date", "url"} — or None; `strict` raises instead of reading an error as none."""

    @abstractmethod
    def generate_classifications_export(self, username: str, password: str, workflow_id: int) -> None:
        """Asks for a new one."""

    @abstractmethod
    def new_client(self, username: str, password: str) -> ZooniverseClient:
        """A logged-in client of its own, for a worker thread's create_subject and update_subject_metadata."""

    @abstractmethod
    def create_subject(self, client: ZooniverseClient, project_id: int, subject_set_id: int, path: Path, metadata: Mapping[str, object]) -> str:
        """Uploads an image as a new subject of the set; its id."""

    @abstractmethod
    def update_subject_metadata(self, client: ZooniverseClient, subject_id: int, changes: Mapping[str, object]) -> None:
        """Merges the changes into the subject's metadata."""

    @abstractmethod
    def write_retryable(self, exc: BaseException) -> bool:
        """Whether creating or updating a subject that failed so is worth trying again."""


class ZooniverseService(ZooniverseAccount):
    """All that the module offers about the account, its projects and subjects: the account's operations and these."""

    @abstractmethod
    def connection_defaults(self) -> ConnectionDefaults:
        """The saved user, and whether a password is saved."""

    @abstractmethod
    def resolve_credentials(self, username: str | None, password: str | None) -> tuple[str, str]:
        """What is given, or the saved one. Raises ValueError naming whatever is still missing."""

    @abstractmethod
    def save_credentials(self, username: str, password: str) -> None:
        """Saves them in the settings."""

    @abstractmethod
    def find_subject_set(self, username: str, password: str, project_id: int, name: str) -> SubjectSetInfo | None:
        """The project's set with exactly this name."""

    @abstractmethod
    def get_or_create_subject_set(self, username: str, password: str, project_id: int, name: str) -> tuple[int, bool]:
        """Its id, and whether it existed already."""

    @abstractmethod
    def lookup(self, zooniverse: tuple[str, str], subject_ids: builtins.list[int]) -> SubjectLookup:
        """The subjects found, each with its Trapper media, and the ids that weren't."""

    @abstractmethod
    def page(self, zooniverse: tuple[str, str], subject_set_id: int, number: int) -> SubjectPageWithMedia:
        """A page of a subject set's subjects, each with its Trapper media."""


class ZooniverseServer(ZooniverseAccount):
    """The Zooniverse server."""

    @abstractmethod
    def create_subject_set(self, username: str, password: str, project_id: int, name: str) -> int:
        """A new one; its id."""

    @abstractmethod
    def lookup_subjects(self, username: str, password: str, subject_ids: builtins.list[int]) -> builtins.list[SubjectDetail]:
        """Those that exist and the user can see."""

    @abstractmethod
    def subject_set_page(self, username: str, password: str, subject_set_id: int, page: int, page_size: int) -> SubjectPage:
        """{"subjects", "page", "page_count", "count"}."""


class SubjectDownloadsService(ABC):
    """Downloading subject sets' images to this computer."""

    @abstractmethod
    def default_output_dir(self) -> Path:
        """"downloads" in the app's documents."""

    @abstractmethod
    def download_stream(
        self, zooniverse: tuple[str, str], subject_set_ids: list[int], output_dir: Path, *, overwrite: bool = False,
        subjects: IdLists = IdLists(),
    ) -> Generator[DownloadEvent, None, None]:
        """Each set goes into a folder of its own, "{id}_{name}". The events of the run:

        - {"type": "subject_set", "id", "name", "total", "folder"} as it starts.
        - {"type": "step", ...} as a subject's image starts downloading.
        - {"type": "subject", ...}, one per subject: "downloaded", "existing", "filtered_out" or "failed" (and why).
        - {"type": "done", ...}: the totals.

        The sets and the folder are checked right away (errors raise here). Closing the iterator stops the download."""


class ImageSession(ABC):
    @abstractmethod
    def retryable(self, exc: BaseException) -> bool:
        """Whether a failed fetch is worth asking again."""

    @abstractmethod
    def fetch(self, url: str, path: Path) -> None:
        """Writes the file at the URL into the path."""


class ImageDownloads(ABC):
    @abstractmethod
    def session(self) -> AbstractContextManager[ImageSession]:
        """Connections that a run's threads share."""
