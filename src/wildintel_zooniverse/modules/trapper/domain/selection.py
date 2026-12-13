# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The Trapper images a run works on, and which of them are uploaded."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class NamedRef:
    pk: int
    name: str


@dataclass(frozen=True)
class DeploymentRef:
    pk: int
    deployment_id: str
    # how many of its images are in the collection
    image_count: int | None = None


@dataclass(frozen=True)
class TrapperSelection:
    """What was chosen in Trapper — never holds credentials."""
    url: str
    research_project: NamedRef
    classification_project: NamedRef
    collection: NamedRef
    deployments: list[DeploymentRef]
    # whether every deployment of the collection was chosen (vs. a subset)
    all_deployments: bool

    def __post_init__(self) -> None:
        if not self.deployments:
            raise ValueError("A selection needs at least one deployment.")


@dataclass
class TrapperSource:
    """Where in Trapper the images of an export or of a metadata update are: its address, an account and what is selected."""
    url: str
    username: str
    password: str
    selection: TrapperSelection
