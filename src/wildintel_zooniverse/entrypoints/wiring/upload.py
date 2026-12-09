# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Puts the upload together (modules.upload)."""
from __future__ import annotations

from dishka import Provider, Scope, provide

from wildintel_zooniverse.modules.camtrapdp.domain.ports import CamtrapService
from wildintel_zooniverse.modules.settings.domain.ports import SettingsService
from wildintel_zooniverse.modules.sessions.domain.ports import SessionsService
from wildintel_zooniverse.modules.trapper.domain.ports import TrapperService
from wildintel_zooniverse.modules.zooniverse.domain.ports import ZooniverseService
from wildintel_zooniverse.modules.upload.application.use_cases import UploadUseCases
from wildintel_zooniverse.modules.upload.domain.ports import UploadService
from wildintel_zooniverse.modules.upload.infrastructure.session_records import ManifestRecords
from wildintel_zooniverse.modules.upload.infrastructure.zooniverse_transfer import ZooniverseTransfers


class UploadProvider(Provider):
    scope = Scope.APP

    @provide
    def upload(self, trapper: TrapperService, zooniverse: ZooniverseService, sessions: SessionsService,
               settings: SettingsService, camtrap: CamtrapService) -> UploadService:
        return UploadUseCases(trapper, zooniverse, sessions, settings, ZooniverseTransfers(zooniverse), ManifestRecords(), camtrap)
