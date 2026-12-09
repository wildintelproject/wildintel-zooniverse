# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The contract of the sessions (SessionsService), what it refuses, and its port: where they are kept."""
from __future__ import annotations

import builtins
from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence

from wildintel_zooniverse.shared.media import MediaId
from wildintel_zooniverse.modules.sessions.domain.records import Manifest, UploadedRecord
from wildintel_zooniverse.shared.documents import Document


class SessionMissing(LookupError):
    """There is no session with that id — reported to the user."""


class SessionsService(ABC):
    """All that the module of the sessions offers. The ones that change a session give it back as it is kept."""

    @abstractmethod
    def save_selection(self, task_id: str | None, *, task: str, source_type: str, selection: Mapping[str, object]) -> Manifest:
        """Keeps the chosen images; None as id makes a new session. `selection` must already be secret-free.
        Raises SessionMissing if the id is not one of the app's."""

    @abstractmethod
    def save_criteria(self, task_id: str, criteria: Mapping[str, object]) -> Manifest:
        """Keeps which of the images get uploaded. Raises SessionMissing."""

    @abstractmethod
    def save_destination(self, task_id: str, destination: Mapping[str, object]) -> Manifest:
        """Keeps where in Zooniverse they go. Raises SessionMissing."""

    @abstractmethod
    def save_media_lists(self, task_id: str, *, include: list[int] | None, exclude: list[int]) -> Manifest:
        """Keeps the only media ids to upload (None: no such list) and those never to. Raises SessionMissing."""

    @abstractmethod
    def save_dry_run(self, task_id: str, result: Mapping[str, object]) -> Manifest:
        """Keeps how the last dry run went. Raises SessionMissing."""

    @abstractmethod
    def save_upload(self, task_id: str, upload: Mapping[str, object], *, done: bool = False) -> Manifest:
        """Adds to what is known of the upload; `done` once every image is uploaded. Raises SessionMissing."""

    @abstractmethod
    def record_uploaded(self, task_id: str, *, media_id: MediaId, subject_id: str) -> None:
        """Notes one uploaded image as soon as it is, so a later run skips it. Safe from several threads."""

    @abstractmethod
    def uploaded(self, task_id: str) -> set[MediaId]:
        """The media ids already uploaded."""

    @abstractmethod
    def read(self, task_id: str) -> Manifest | None:
        """The session, or None if there is none that can be read."""

    @abstractmethod
    def list(self) -> builtins.list[Manifest]:
        """The unfinished sessions, newest first. A finished one left behind is removed."""

    @abstractmethod
    def discard(self, task_id: str) -> None:
        """Removes a session; nothing happens if there is none."""

    @abstractmethod
    def cached_deployment(self, task_id: str, deployment_pk: int) -> builtins.list[Document] | None:
        """A deployment's images as fetched from Trapper in this session, or None."""

    @abstractmethod
    def cache_deployment(self, task_id: str, deployment_pk: int, images: Sequence[Mapping[str, object]]) -> None:
        """Keeps them, so Trapper is not asked again. Raises OSError."""

    @abstractmethod
    def now(self) -> str:
        """The moment, as the sessions write it (ISO 8601, UTC)."""


class KeptSessions(ABC):
    """Where the sessions are kept. The ids it is given are already checked."""

    @abstractmethod
    def ids(self) -> list[str]:
        """The ids of all that is kept."""

    @abstractmethod
    def read(self, task_id: str) -> Manifest | None:
        """The session, or None."""

    @abstractmethod
    def write(self, task_id: str, manifest: Manifest) -> None:
        """Writes it, whole or not at all."""

    @abstractmethod
    def remove(self, task_id: str) -> None:
        """Removes everything of it."""

    @abstractmethod
    def add_uploaded(self, task_id: str, record: UploadedRecord) -> None:
        """Appends a record of an uploaded image."""

    @abstractmethod
    def uploaded(self, task_id: str) -> list[UploadedRecord]:
        """The records that can be read."""

    @abstractmethod
    def read_cache(self, task_id: str, deployment_pk: int) -> list[Document] | None:
        """A cached deployment, or None."""

    @abstractmethod
    def write_cache(self, task_id: str, deployment_pk: int, images: Sequence[Mapping[str, object]]) -> None:
        """Caches a deployment."""
