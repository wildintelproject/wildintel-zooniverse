# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Where in Zooniverse a run's images go — never holds credentials."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ZooniverseProjectRef:
    id: int
    name: str
    slug: str


@dataclass(frozen=True)
class ZooniverseDestination:
    project: ZooniverseProjectRef
    # as wildintel-tools does: a subject set of the project with this name is reused; otherwise one is created
    subject_set_name: str

    def __post_init__(self) -> None:
        if not self.subject_set_name:
            raise ValueError("The destination needs a subject set name.")
