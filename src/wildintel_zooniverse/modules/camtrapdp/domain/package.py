# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""A Camtrap DP package as the upload needs it, and which of it a run works on."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

PackageSource = Literal["folder", "url"]


class CamtrapError(ValueError):
    """The package can't be read, or isn't a Camtrap DP one."""


@dataclass(frozen=True)
class CamtrapSelection:
    """What was chosen of a package."""
    # a folder of this computer, or the address of a zip with the whole package
    source: PackageSource
    location: str
    title: str
    deployments: list[str]
    # whether the images the package marks as not public (filePublic false) are uploaded too
    include_private: bool = False

    def __post_init__(self) -> None:
        if not self.deployments:
            raise ValueError("A selection needs at least one deployment.")


@dataclass(frozen=True)
class PackageMedia:
    media_id: str
    deployment_id: str
    timestamp: datetime
    file_path: str
    file_public: bool
    file_name: str
    media_type: str


@dataclass(frozen=True)
class PackageObservation:
    deployment_id: str
    observation_type: str
    # of one image, or — with no media id — of every image of its deployment between start and end
    media_id: str | None
    start: datetime | None
    end: datetime | None


@dataclass(frozen=True)
class Package:
    # where its files are
    root: str
    title: str
    # the licence of its media, if it says one
    media_license: str | None
    media: list[PackageMedia]
    observations: list[PackageObservation]
