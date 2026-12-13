# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The contract of the upload (UploadService) and its ports."""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Generator, Mapping
from pathlib import Path

from wildintel_zooniverse.modules.camtrapdp.domain.package import CamtrapSelection
from wildintel_zooniverse.modules.sessions.domain.records import Manifest
from wildintel_zooniverse.modules.upload.domain.records import UploadEvent
from wildintel_zooniverse.modules.trapper.domain.selection import TrapperSelection
from wildintel_zooniverse.shared.sampling import UploadCriteria, Candidate
from wildintel_zooniverse.modules.upload.domain.destination import ZooniverseDestination
from wildintel_zooniverse.modules.upload.domain.run import TransferSettings, UploadRun


class UploadService(ABC):
    """All that the module of the upload offers."""

    @abstractmethod
    def load_run(self, task_id: str) -> UploadRun:
        """Raises SessionMissing (a LookupError) if there is no such session, ValueError if it hasn't a destination yet."""

    @abstractmethod
    def transfer_settings(self) -> TransferSettings:
        """The saved ones."""

    @abstractmethod
    def run_stream(
        self, run: UploadRun, trapper: tuple[str, str, str] | None, zooniverse: tuple[str, str], *, dry_run: bool,
        skip_in_subject_set: bool = False, settings: TransferSettings | None = None,
    ) -> Generator[UploadEvent, None, None]:
        """Uploads, or simulates it, giving the events of the run:

        - {"type": "start", ...}: the subject set the images go to — "exists" says whether it did before. A real run
          creates it if not; a dry run leaves its id null then.
        - With skip_in_subject_set and the set already there: {"type": "checking", "done", "total"} as its subjects are
          listed, then {"type": "checked", "media"}.
        - {"type": "fetching", "deployment_id"}, then {"type": "deployment", ...} with its counts.
        - {"type": "step", "step": "download" | "upload", ...} as each step of an image starts.
        - {"type": "image", ...}, one per image kept: "uploaded", "skipped" (with its "reason": "session" or
          "subject_set") or "failed" (with the step and why).
        - {"type": "done", ...}: the totals, also saved into the session.

        The source (Trapper, whose credentials `trapper` are, or a package, then None) and Zooniverse are checked right
        away (errors raise here). Closing the iterator stops the run.
        `settings` defaults to the saved ones."""


class Transfer(ABC):
    """An image's two steps. Called from several threads at once."""

    @abstractmethod
    def download_retryable(self, exc: BaseException) -> bool:
        """Whether a failed download is worth asking again."""

    @abstractmethod
    def download(self, image: Candidate, path: Path) -> None: ...

    @abstractmethod
    def upload(self, path: Path, metadata: Mapping[str, object]) -> str | None:
        """The new subject's id — None when nothing was uploaded."""

    @abstractmethod
    def close(self) -> None: ...


class Transfers(ABC):
    @abstractmethod
    def to_subject_set(self, credentials: tuple[str, str], project_id: int, subject_set_id: int, *, local_files: bool) -> Transfer:
        """The real one. Only with `local_files` is an image read from this computer — a Camtrap DP folder's."""


class SessionRuns(ABC):
    """Reading what a session keeps as the run's records."""

    @abstractmethod
    def read(self, manifest: Manifest) -> tuple[TrapperSelection | CamtrapSelection, UploadCriteria, ZooniverseDestination]:
        """Its selection, criteria and destination."""
