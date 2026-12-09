# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The events of a run of the upload, as it streams them."""
from __future__ import annotations

from typing import Literal, NotRequired, TypedDict

from wildintel_zooniverse.shared.media import MediaId
from wildintel_zooniverse.modules.trapper.domain.records import DeploymentSummary


class SubjectSetTarget(TypedDict):
    name: str
    id: int | None
    exists: bool


class Started(TypedDict):
    type: Literal["start"]
    dry_run: bool
    subject_set: SubjectSetTarget


class Checking(TypedDict):
    type: Literal["checking"]
    done: int
    total: int


class Checked(TypedDict):
    type: Literal["checked"]
    subjects: int
    media: int


class Fetching(TypedDict):
    type: Literal["fetching"]
    deployment_id: str


class DeploymentToUpload(DeploymentSummary):
    type: Literal["deployment"]
    filtered_out: int


class ImageProgress(TypedDict):
    # "step" as each of an image's steps starts; "image" with how it ended
    type: Literal["step", "image"]
    media_id: MediaId
    deployment_id: str
    file_name: str
    step: NotRequired[Literal["download", "upload"]]
    status: NotRequired[Literal["uploaded", "skipped", "failed"]]
    reason: NotRequired[Literal["session", "subject_set"]]
    detail: NotRequired[str]
    subject_id: NotRequired[str | None]


class UploadDone(TypedDict):
    type: Literal["done"]
    dry_run: bool
    uploaded: int
    skipped: int
    failed: int
    filtered_out: int


UploadEvent = Started | Checking | Checked | Fetching | DeploymentToUpload | ImageProgress | UploadDone
