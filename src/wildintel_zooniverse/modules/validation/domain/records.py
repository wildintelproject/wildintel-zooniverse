# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The report of a validation, and the events of its run."""
from __future__ import annotations

from typing import Literal, NotRequired, TypedDict

from wildintel_zooniverse.modules.trapper.domain.records import DeploymentSummary
from wildintel_zooniverse.shared.documents import Document


class ListedMedia(TypedDict):
    """A listed subject, with the Trapper media it is of."""
    id: int
    media_id: int | None
    metadata: Document


class ExpectedImage(TypedDict):
    media_id: int
    deployment_id: str
    file_name: str | None


class MediaSubjects(TypedDict):
    media_id: int
    subject_ids: list[int]


class MetadataIssue(TypedDict):
    subject_id: int
    media_id: int | None
    issues: list[str]


class SubjectSetRef(TypedDict):
    id: int
    name: str


class DeploymentCounts(TypedDict):
    deployment_id: str
    expected: int
    uploaded: int
    missing: int


class Report(TypedDict):
    type: Literal["report"]
    subject_set: SubjectSetRef
    subjects: int
    media: int
    uploaded: list[MediaSubjects]
    duplicated: list[MediaSubjects]
    unmatched: list[int]
    metadata_issues: list[MetadataIssue]
    compared: bool
    # only when compared with Trapper
    expected: NotRequired[int]
    missing: NotRequired[list[ExpectedImage]]
    extra: NotRequired[list[MediaSubjects]]
    deployments: NotRequired[list[DeploymentCounts]]


class SubjectsListing(TypedDict):
    type: Literal["subjects"]
    id: int
    name: str
    total: int


class Progress(TypedDict):
    type: Literal["progress"]
    phase: Literal["subjects"]
    done: int


class TrapperListing(TypedDict):
    type: Literal["trapper"]
    total: int


class DeploymentListed(DeploymentSummary):
    type: Literal["deployment"]


class ValidationDone(TypedDict):
    type: Literal["done"]


ValidationEvent = SubjectsListing | Progress | TrapperListing | DeploymentListed | Report | ValidationDone
