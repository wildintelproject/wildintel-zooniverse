# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Puts the export of the classifications together (modules.classifications)."""
from __future__ import annotations

from dishka import Provider, Scope, provide

from wildintel_zooniverse.modules.settings.domain.ports import SettingsService
from wildintel_zooniverse.modules.trapper.domain.ports import TrapperService
from wildintel_zooniverse.modules.zooniverse.domain.ports import ZooniverseService
from wildintel_zooniverse.modules.classifications.application.use_cases import ClassificationsExportUseCases
from wildintel_zooniverse.modules.classifications.domain.ports import (
    ClassificationsExportService,
)
from wildintel_zooniverse.modules.classifications.infrastructure.export_folders import ExportFolders
from wildintel_zooniverse.modules.classifications.infrastructure.trapper_observations import TrapperObservationsOfTrapper
from wildintel_zooniverse.modules.classifications.infrastructure.web_downloads import WebDownloads
from wildintel_zooniverse.modules.classifications.infrastructure.zooniverse_exports import ZooniverseExportsOfZooniverse
from wildintel_zooniverse.shared import folders


class ClassificationsProvider(Provider):
    scope = Scope.APP

    @provide
    def export(self, zooniverse: ZooniverseService, trapper: TrapperService,
               settings: SettingsService) -> ClassificationsExportService:
        return ClassificationsExportUseCases(
            ZooniverseExportsOfZooniverse(zooniverse), TrapperObservationsOfTrapper(trapper), WebDownloads(), ExportFolders(),
            settings, lambda: folders.get_app_documents_dir(),
        )
