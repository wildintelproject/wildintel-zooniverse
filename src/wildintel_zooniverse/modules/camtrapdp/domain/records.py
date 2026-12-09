# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""What is said of a package before choosing from it."""
from __future__ import annotations

from typing import TypedDict

from wildintel_zooniverse.modules.camtrapdp.domain.package import PackageSource


class DeploymentImages(TypedDict):
    deployment_id: str
    images: int
    # of them, those the package marks as not public
    private: int
    # of them, those whose file can't be found
    missing: int


class PackageSummary(TypedDict):
    source: PackageSource
    location: str
    title: str
    media_license: str | None
    deployments: list[DeploymentImages]
    # media that are not images (videos, sounds…), which are not uploaded
    other_media: int
