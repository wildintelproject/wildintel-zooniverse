# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""What the web API of the camtrapdp module receives and answers: the models of its routes (#191)."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

from wildintel_zooniverse.shared.answers import ExactAnswer


class CamtrapInspectRequest(BaseModel):
    source: Literal["folder", "url"]
    location: str = Field(min_length=1)


class DeploymentImagesAnswer(ExactAnswer):
    deployment_id: str
    images: int
    private: int
    missing: int


class PackageSummaryAnswer(ExactAnswer):
    source: Literal["folder", "url"]
    location: str
    title: str
    media_license: Optional[str] = None
    deployments: list[DeploymentImagesAnswer]
    other_media: int
