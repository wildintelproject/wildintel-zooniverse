# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The shapes the sessions keep, as their JSON files hold them. The selection, the criteria, the destination and the
results are their writers' own records: the sessions only keep them."""
from __future__ import annotations

from typing import NotRequired, TypedDict

from wildintel_zooniverse.shared.media import MediaId
from wildintel_zooniverse.shared.documents import Document


class MediaLists(TypedDict):
    include: list[int] | None
    exclude: list[int]


class Manifest(TypedDict):
    task_id: str
    created_at: str
    updated_at: str
    # "selected", "filtered", "destination", "uploading" or "done" (see domain.session)
    phase: str
    status: str
    error: str | None
    task: str
    source_type: str
    selection: Document
    criteria: NotRequired[Document]
    destination: NotRequired[Document]
    media_lists: NotRequired[MediaLists]
    last_dry_run: NotRequired[Document]
    upload: NotRequired[Document]


class UploadedRecord(TypedDict):
    media_id: MediaId
    subject_id: str
    at: str
