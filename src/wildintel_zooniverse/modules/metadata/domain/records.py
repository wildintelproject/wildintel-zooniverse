# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The changes to a subject's metadata, and the events of a run of the update."""
from __future__ import annotations

from typing import Literal, NotRequired, TypedDict


class Change(TypedDict):
    field: str
    old: object
    new: str


class TrapperListing(TypedDict):
    type: Literal["trapper"]
    total: int


class DeploymentMedia(TypedDict):
    type: Literal["deployment"]
    deployment_id: str
    media: int


class SubjectsListing(TypedDict):
    type: Literal["subjects"]
    id: int
    name: str
    total: int


SubjectStatus = Literal["unchanged", "unmatched", "not_found", "would_update", "updated", "failed", "filtered_out"]


class SubjectChanged(TypedDict):
    type: Literal["subject"]
    subject_id: int
    media_id: int | None
    changes: list[Change]
    status: NotRequired[SubjectStatus]
    detail: NotRequired[str]


class UpdateDone(TypedDict):
    type: Literal["done"]
    dry_run: bool
    unchanged: int
    unmatched: int
    not_found: int
    would_update: int
    updated: int
    failed: int
    filtered_out: int


MetadataEvent = TrapperListing | DeploymentMedia | SubjectsListing | SubjectChanged | UpdateDone
