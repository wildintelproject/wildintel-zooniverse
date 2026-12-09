# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Puts the metadata together (modules.metadata)."""
from __future__ import annotations

from dishka import Provider, Scope, provide

from wildintel_zooniverse.modules.settings.domain.ports import SettingsService
from wildintel_zooniverse.modules.trapper.domain.ports import TrapperService
from wildintel_zooniverse.modules.zooniverse.domain.ports import ZooniverseService
from wildintel_zooniverse.modules.metadata.application.use_cases import MetadataUseCases
from wildintel_zooniverse.modules.metadata.domain.ports import MetadataService


class MetadataProvider(Provider):
    scope = Scope.APP

    @provide
    def metadata(self, zooniverse: ZooniverseService, trapper: TrapperService, settings: SettingsService) -> MetadataService:
        return MetadataUseCases(zooniverse, trapper, settings)
