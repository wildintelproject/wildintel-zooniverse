# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Puts Trapper together (modules.trapper)."""
from __future__ import annotations

from dishka import Provider, Scope, provide

from wildintel_zooniverse.modules.settings.domain.ports import SettingsService
from wildintel_zooniverse.modules.sessions.domain.ports import SessionsService
from wildintel_zooniverse.modules.trapper.application.use_cases import TrapperUseCases
from wildintel_zooniverse.modules.trapper.domain.ports import TrapperService
from wildintel_zooniverse.modules.trapper.infrastructure.import_files import CsvImportFiles
from wildintel_zooniverse.modules.trapper.infrastructure.sdk import SdkTrapperServer


class TrapperProvider(Provider):
    scope = Scope.APP

    @provide
    def trapper(self, settings: SettingsService, sessions: SessionsService) -> TrapperService:
        return TrapperUseCases(SdkTrapperServer(), CsvImportFiles(), settings, sessions)
