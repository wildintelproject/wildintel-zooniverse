# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""What the web API of the trapper module receives and answers: the models of its routes (#191)."""
from __future__ import annotations

from typing import Optional

from wildintel_zooniverse.shared.answers import ExactAnswer
from wildintel_zooniverse.shared.credentials import TrapperCredentials


class ClassificationProjectsRequest(TrapperCredentials):
    research_project_pk: int


class CollectionsRequest(TrapperCredentials):
    classification_project_pk: int


class DeploymentsRequest(TrapperCredentials):
    research_project_pk: int
    # The collection's own pk (Trapper's collection_pk) — its deployments are
    # the research project's own with images in it.
    collection_pk: int


class TrapperConnectionDefaultsAnswer(ExactAnswer):
    base_url: Optional[str] = None
    user_name: Optional[str] = None
    has_password: bool


class TrapperConnectionTestAnswer(ExactAnswer):
    ok: bool
    research_projects_count: int


class TrapperResearchProject(ExactAnswer):
    pk: int
    name: str
    acronym: Optional[str] = None


class TrapperClassificationProject(ExactAnswer):
    pk: int
    name: str
    is_active: bool


class TrapperCollection(ExactAnswer):
    pk: int
    name: str
    status: Optional[str] = None
    total_count: Optional[int] = None
    classified_count: Optional[int] = None
    approved_count: Optional[int] = None


class TrapperDeployment(ExactAnswer):
    pk: int
    deployment_id: str
    location_id: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    image_count: int


class ResearchProjectsAnswer(ExactAnswer):
    results: list[TrapperResearchProject]


class ClassificationProjectsAnswer(ExactAnswer):
    results: list[TrapperClassificationProject]


class CollectionsAnswer(ExactAnswer):
    results: list[TrapperCollection]


class DeploymentsAnswer(ExactAnswer):
    results: list[TrapperDeployment]
