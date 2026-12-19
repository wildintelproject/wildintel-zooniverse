# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""What the web API of the zooniverse module receives and answers: the models of its routes (#191)."""
from __future__ import annotations

from typing import Any, Optional

from pydantic import Field

from wildintel_zooniverse.shared.answers import ExactAnswer
from wildintel_zooniverse.shared.credentials import ZooniverseCredentials


class SubjectSetsRequest(ZooniverseCredentials):
    project_id: int


class DownloadSubjectSetsRequest(ZooniverseCredentials):
    subject_set_ids: list[int] = Field(min_length=1)
    # Blank: the app's own downloads folder (see
    # SubjectDownloadsService.default_output_dir).
    output_dir: Optional[str] = None
    # Download again images already in the folder.
    overwrite: bool = False
    # Only these subjects (None: no such list), never these.
    include_subjects: Optional[list[int]] = None
    exclude_subjects: list[int] = Field(default_factory=list)


class WorkflowsRequest(ZooniverseCredentials):
    project_id: int


class WorkflowExportRequest(ZooniverseCredentials):
    workflow_id: int


class LookupSubjectsRequest(ZooniverseCredentials):
    subject_ids: list[int] = Field(min_length=1, max_length=5000)


class SubjectSetPageRequest(ZooniverseCredentials):
    subject_set_id: int
    page: int = Field(default=1, ge=1)


class ZooniverseConnectionDefaultsAnswer(ExactAnswer):
    user_name: Optional[str] = None
    has_password: bool


class ZooniverseAccountAnswer(ExactAnswer):
    ok: bool
    login: str
    display_name: str


class ZooniverseProjectAnswer(ExactAnswer):
    id: int
    display_name: str
    slug: str


class ZooniverseSubjectSetAnswer(ExactAnswer):
    id: int
    display_name: str
    subjects_count: int


class ZooniverseWorkflowAnswer(ExactAnswer):
    id: int
    display_name: str
    active: bool
    # whether the app can retrieve its classifications (a workflow of the registry)
    exportable: bool


class ProjectsAnswer(ExactAnswer):
    results: list[ZooniverseProjectAnswer]


class SubjectSetsAnswer(ExactAnswer):
    results: list[ZooniverseSubjectSetAnswer]


class WorkflowsAnswer(ExactAnswer):
    results: list[ZooniverseWorkflowAnswer]


class ClassificationsExportAnswer(ExactAnswer):
    state: Optional[str] = None
    pending: bool
    updated_at: Optional[str] = None
    file_date: Optional[str] = None


class WorkflowExportAnswer(ExactAnswer):
    """The workflow's latest classifications export, or none when it has never been requested."""

    export: Optional[ClassificationsExportAnswer] = None


class SubjectAnswer(ExactAnswer):
    id: int
    images: list[str]
    metadata: dict[str, Any]
    subject_sets: list[int]
    created_at: Optional[str] = None
    # the id of the Trapper media it was made of, when it was
    media_id: Optional[int] = None


class SubjectLookupAnswer(ExactAnswer):
    subjects: list[SubjectAnswer]
    not_found: list[int]


class SubjectPageAnswer(ExactAnswer):
    subjects: list[SubjectAnswer]
    page: int
    page_count: int
    count: int
    page_size: int


class DownloadDefaultsAnswer(ExactAnswer):
    output_dir: str
