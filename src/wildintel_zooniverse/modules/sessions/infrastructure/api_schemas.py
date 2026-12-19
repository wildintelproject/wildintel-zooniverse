# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""What the web API of the sessions module receives and answers: the models of its routes (#191)."""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field

from wildintel_zooniverse.shared.answers import Answer


class SaveMediaListsRequest(BaseModel):
    task_id: str
    # Only these Trapper media ids are uploaded — None: no such list.
    include: Optional[list[int]] = None
    # These never are.
    exclude: list[int] = Field(default_factory=list)


class ZooniverseProjectRef(BaseModel):
    id: int
    name: str
    slug: str


class MediaListsAnswer(Answer):
    """Both are always saved (``session.media_lists``): ``include`` is null when there is no whitelist."""

    include: Optional[list[int]]
    exclude: list[int]


class ManifestAnswer(Answer):
    """An unfinished session, with what each step of the wizard saved in it (a step that is not yet done is not there)."""

    task_id: str
    created_at: str
    updated_at: Optional[str] = None
    phase: str
    status: str
    error: Optional[str] = None
    task: str
    source_type: str
    selection: dict[str, Any]
    criteria: Optional[dict[str, Any]] = None
    destination: Optional[dict[str, Any]] = None
    media_lists: Optional[MediaListsAnswer] = None
    last_dry_run: Optional[dict[str, Any]] = None
    upload: Optional[dict[str, Any]] = None
