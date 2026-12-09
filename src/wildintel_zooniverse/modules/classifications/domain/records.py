# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The rows and files of an export of classifications, and the events of its run."""
from __future__ import annotations

from typing import Literal, TypedDict

# A row of one of the export's CSVs, by column.
Row = dict[str, object]


class WrittenFile(TypedDict):
    path: str
    rows: int
    bytes: int


class SizedFile(TypedDict):
    path: str
    bytes: int


class WorkflowRef(TypedDict):
    id: int
    name: str


class ExportState(TypedDict):
    type: Literal["export"]
    state: Literal["generating", "ready"]
    updated_at: str | None


class RowsRead(TypedDict):
    type: Literal["classifications"]
    rows: int
    bytes: int
    total_bytes: int | None


class RowsDone(TypedDict):
    type: Literal["classifications_done"]
    rows: int
    subjects: int


class TrapperListing(TypedDict):
    type: Literal["trapper"]
    total: int


class DeploymentObservations(TypedDict):
    type: Literal["deployment"]
    deployment_id: str
    media: int
    observations: int


class SubjectsToVote(TypedDict):
    type: Literal["subjects"]
    total: int


class VotingProgress(TypedDict):
    type: Literal["progress"]
    done: int


class ExportDone(TypedDict):
    type: Literal["done"]
    workflow: WorkflowRef
    subjects: int
    trapper_media: int
    exported: int
    observations: int
    rows: int
    merged_subjects: int
    skipped: dict[str, int]
    samples: dict[str, list[int]]
    files: list[WrittenFile]
    zoo_annotations_file: WrittenFile | None
    raw_export_file: SizedFile | None
    output_dir: str
    run_dir: str | None
    trapper_import_url: str


ExportEvent = (ExportState | RowsRead | RowsDone | TrapperListing | DeploymentObservations | SubjectsToVote | VotingProgress
               | ExportDone)
