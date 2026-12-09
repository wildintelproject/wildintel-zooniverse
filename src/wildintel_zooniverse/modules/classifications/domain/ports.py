# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The contract of the classifications (ClassificationsExportService) and its ports: Zooniverse, Trapper and the files."""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Generator, Iterator
from contextlib import AbstractContextManager
from pathlib import Path
from typing import TextIO

from wildintel_zooniverse.modules.classifications.domain.records import ExportEvent, Row, WrittenFile
from wildintel_zooniverse.modules.zooniverse.domain.records import ClassificationsExport
from wildintel_zooniverse.modules.classifications.domain.export import TrapperSource


class ClassificationsExportService(ABC):
    """All that the module of the classifications offers."""

    @abstractmethod
    def default_output_dir(self) -> Path:
        """The settings' export folder, or "exports" in the app's documents."""

    @abstractmethod
    def export_stream(
        self, zooniverse: tuple[str, str], workflow_id: int, trapper: TrapperSource, output_dir: Path, *,
        regenerate: bool = False, save_zoo_annotations: bool = True, save_raw_export: bool = False,
        classified_by: str | None = None, max_file_size_mb: float | None = None,
    ) -> Generator[ExportEvent, None, None]:
        """Writes the workflow's classifications as a Trapper observations CSV, giving the events of the run:

        - {"type": "export", "state", "updated_at"}: the classifications export — "generating" while a new one is made,
          then "ready".
        - {"type": "classifications", "rows", "bytes", "total_bytes"} as it downloads; then
          {"type": "classifications_done", "rows", "subjects"}.
        - {"type": "trapper", "total"}, then {"type": "deployment", "deployment_id", "media", "observations"} per one.
        - {"type": "subjects", "total"}, then {"type": "progress", "done"} as subjects are voted.
        - {"type": "done", ...}: the files written and the counts.

        Everything goes into a folder of its own inside `output_dir`, named after the workflow, the collection and the
        time; with `save_raw_export`, Zooniverse's own classifications CSV among it. The workflow (and that it can be
        exported: UnsupportedWorkflow), Trapper's connection and collection, and the folder are checked right away, so
        errors raise here. Closing the iterator stops it, nothing written."""


class ZooniverseExports(ABC):
    """What the export asks of Zooniverse."""

    # a new export of a workflow can't be asked for again before this
    cooldown_s: int

    @abstractmethod
    def workflow_name(self, credentials: tuple[str, str], workflow_id: int) -> str:
        """Its name."""

    @abstractmethod
    def latest(self, credentials: tuple[str, str], workflow_id: int, *, strict: bool = False) -> ClassificationsExport | None:
        """The latest classifications export, or None."""

    @abstractmethod
    def generate(self, credentials: tuple[str, str], workflow_id: int) -> None:
        """Asks for a new one."""


class TrapperObservations(ABC):
    """What the export asks of Trapper."""

    @abstractmethod
    def by_deployment(self, source: TrapperSource) -> Iterator[tuple[str, dict[int, list[int]]]]:
        """Each deployment with the observation ids of its media. The connection is checked right away."""


class Downloads(ABC):
    """Reading a file of the web."""

    @abstractmethod
    def lines(self, url: str) -> AbstractContextManager[tuple[int | None, Iterator[str]]]:
        """Its size, if it says it, and its lines."""


class ExportFiles(ABC):
    """Where the export writes."""

    @abstractmethod
    def make_folder(self, folder: Path) -> None:
        """Makes it and those above. Raises OSError."""

    @abstractmethod
    def is_folder(self, path: Path) -> bool:
        """Whether there is one."""

    @abstractmethod
    def open_text(self, path: Path) -> TextIO:
        """A file to write into."""

    @abstractmethod
    def discard(self, path: Path) -> None:
        """Removes a half-written file, and its folder if it is left empty."""

    @abstractmethod
    def write_csv(self, path: Path, rows: list[Row], fields: list[str]) -> WrittenFile:
        """Writes them: {"path", "rows", "bytes"}."""

    @abstractmethod
    def size(self, path: Path) -> int:
        """Its bytes."""
