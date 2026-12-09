# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Puts Zooniverse together (modules.zooniverse)."""
from __future__ import annotations

from dishka import Provider, Scope, provide

from wildintel_zooniverse.modules.settings.domain.ports import SettingsService
from wildintel_zooniverse.modules.zooniverse.application.downloads import SubjectDownloadUseCases
from wildintel_zooniverse.modules.zooniverse.application.use_cases import ZooniverseUseCases
from wildintel_zooniverse.modules.zooniverse.domain.ports import SubjectDownloadsService, ZooniverseService
from wildintel_zooniverse.modules.zooniverse.infrastructure.http_images import HttpImageDownloads
from wildintel_zooniverse.modules.zooniverse.infrastructure.panoptes import PanoptesServer
from wildintel_zooniverse.shared import folders
from wildintel_zooniverse.shared.retry import RetryPolicy


class ZooniverseProvider(Provider):
    scope = Scope.APP

    @provide
    def zooniverse(self, settings: SettingsService) -> ZooniverseService:
        def listing_policy() -> RetryPolicy:
            zoo = settings.load().ZOONIVERSE
            return RetryPolicy.from_delay(zoo.upload_attempts, zoo.upload_retry_delay)

        return ZooniverseUseCases(PanoptesServer(listing_policy), settings)

    @provide
    def downloads(self, zooniverse: ZooniverseService, settings: SettingsService) -> SubjectDownloadsService:
        return SubjectDownloadUseCases(zooniverse, HttpImageDownloads(), settings, lambda: folders.get_app_documents_dir())
