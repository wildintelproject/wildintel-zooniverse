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


@dataclass(frozen=True)
class UploadCriteria:
    """Which of the selection's images get uploaded (see sampling). The defaults are wildintel-tools' own."""
    # seconds between two consecutive images that still keep them in the same sequence
    max_interval: int = 90
    # images kept from each sequence: the first ones, one halfway to the last, and the last
    images_per_sequence: int = 5
    # only images with an observation other than "unclassified". Off by default: an unclassified image has no
    # detections (below the approval threshold, or not processed yet), and leaving it out would shorten its sequence
    only_classified: bool = False
    # remove images with humans / vehicles from every sequence but a deployment's first and last
    remove_middle_humans: bool = True
    remove_middle_vehicles: bool = False
    # a sequence left with only "empty" images is reduced to its second image — wildintel-tools' own
    collapse_empty_sequences: bool = False

    def __post_init__(self) -> None:
        if self.max_interval < 1 or self.images_per_sequence < 1:
            raise ValueError("The criteria's interval and images per sequence must be at least 1.")
