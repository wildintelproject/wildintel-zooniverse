# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The shapes of what is asked of Trapper, as the app passes them on."""
from __future__ import annotations

from typing import Literal, NotRequired, TypedDict

from wildintel_zooniverse.shared.media import MediaId


class ConnectionDefaults(TypedDict):
    base_url: str | None
    user_name: str | None
    has_password: bool


class ConnectionTest(TypedDict):
    ok: bool
    research_projects_count: int


class ResearchProject(TypedDict):
    pk: int
    name: str
    acronym: str | None


class ClassificationProject(TypedDict):
    pk: int
    name: str
    is_active: bool


class CollectionInfo(TypedDict):
    pk: int
    name: str
    status: str | None
    total_count: int | None
    classified_count: int | None
    approved_count: int | None


class DeploymentInfo(TypedDict):
    pk: int
    deployment_id: str
    location_id: str | None
    start_date: str | None
    end_date: str | None
    image_count: int


class CachedImage(TypedDict):
    """A Candidate as a session caches it."""
    media_id: MediaId
    deployment_id: str
    timestamp: str
    public: bool
    observation_types: list[str]
    file_url: str | None
    file_name: str | None


class SequenceData(TypedDict):
    """A sequence and what became of each of its images, by media id."""
    number: int
    start: str
    end: str
    duration_s: int
    images: int
    order: list[MediaId]
    uploaded: list[MediaId]
    not_sampled: list[MediaId]
    removed_human: list[MediaId]
    removed_vehicle: list[MediaId]
    collapsed_empty: list[MediaId]


class DeploymentSummary(TypedDict):
    """What the criteria keep of a deployment."""
    deployment_id: str
    images: int
    candidates: int
    sequences: int
    removed_middle: int
    selected: int
    # only when the detail is asked for
    sequence_detail: NotRequired[list[SequenceData]]


# ── the events of an import of CSVs ──

class ImportingFile(TypedDict):
    type: Literal["file"]
    path: str
    index: int
    total: int


class FileFailed(TypedDict):
    type: Literal["failed"]
    path: str
    detail: str


class FileImported(TypedDict):
    type: Literal["imported"]
    path: str
    message: str | None
    task_id: str | None


class ImportDone(TypedDict):
    type: Literal["done"]
    imported: int
    failed: int


ImportEvent = ImportingFile | FileFailed | FileImported | ImportDone
