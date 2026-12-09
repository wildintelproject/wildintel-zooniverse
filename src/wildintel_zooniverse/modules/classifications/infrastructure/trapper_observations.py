# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The observations an export updates, through the contract of Trapper."""
from __future__ import annotations

from collections.abc import Iterator

from wildintel_zooniverse.modules.classifications.domain.export import TrapperSource
from wildintel_zooniverse.modules.classifications.domain.ports import TrapperObservations
from wildintel_zooniverse.modules.trapper.domain.ports import TrapperService


class TrapperObservationsOfTrapper(TrapperObservations):
    def __init__(self, trapper: TrapperService) -> None:
        self._trapper = trapper

    def by_deployment(self, source: TrapperSource) -> Iterator[tuple[str, dict[int, list[int]]]]:
        return self._trapper.observation_index_stream(source.url, source.username, source.password, source.selection)
