# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The shapes of what is asked of Zooniverse, as the app passes them on."""
from __future__ import annotations

from typing import Literal, NotRequired, TypedDict

from wildintel_zooniverse.shared.documents import Document


class ConnectionDefaults(TypedDict):
    user_name: str | None
    has_password: bool


class Account(TypedDict):
    ok: bool
    login: str
    display_name: str


class ProjectInfo(TypedDict):
    id: int
    display_name: str
    slug: str


class SubjectSetInfo(TypedDict):
    id: int
    display_name: str
    subjects_count: int


class WorkflowInfo(TypedDict):
    id: int
    display_name: str
    active: bool


class ListedSubject(TypedDict):
    """A subject as a subject set is listed."""
    id: int
    url: str | None
    file_name: str
    metadata: Document


class SubjectDetail(TypedDict):
    id: int
    images: list[str]
    metadata: Document
    subject_sets: list[int]
    created_at: str | None


class SubjectWithMedia(SubjectDetail):
    media_id: int | None


class SubjectPage(TypedDict):
    subjects: list[SubjectDetail]
    page: int
    page_count: int
    count: int


class SubjectPageWithMedia(TypedDict):
    subjects: list[SubjectWithMedia]
    page: int
    page_count: int
    count: int
    page_size: int


class SubjectLookup(TypedDict):
    subjects: list[SubjectWithMedia]
    not_found: list[int]


class ClassificationsExport(TypedDict):
    state: str | None
    pending: bool
    updated_at: str | None
    file_date: str | None
    url: str | None


class TrapperMetadata(TypedDict):
    """What a subject made of a Trapper image says of it."""
    external_id: str
    preview: str
    link: str
    thumbnail: str
    origin: str
    license: str
    image_name: str


# ── the events of a download of subject sets ──

class SubjectSetStarted(TypedDict):
    type: Literal["subject_set"]
    id: int
    name: str
    total: int
    folder: str


class SubjectDownload(TypedDict):
    # "step" as its image starts downloading; "subject" with how it ended
    type: Literal["step", "subject"]
    subject_set_id: int
    subject_id: int
    file_name: str
    status: NotRequired[Literal["downloaded", "existing", "filtered_out", "failed"]]
    detail: NotRequired[str]


class DownloadDone(TypedDict):
    type: Literal["done"]
    downloaded: int
    existing: int
    failed: int
    filtered_out: int
    output_dir: str


DownloadEvent = SubjectSetStarted | SubjectDownload | DownloadDone
