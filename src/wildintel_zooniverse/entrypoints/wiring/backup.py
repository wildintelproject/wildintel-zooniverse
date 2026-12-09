# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Puts the backups together (modules.backup)."""
from __future__ import annotations

from datetime import datetime

from dishka import Provider, Scope, provide

from wildintel_zooniverse.modules.backup.application.use_cases import BackupUseCases
from wildintel_zooniverse.modules.backup.domain.ports import BackupService
from wildintel_zooniverse.modules.backup.infrastructure.configs_kept import KeptConfigsOfABackup
from wildintel_zooniverse.modules.backup.infrastructure.reports_kept import KeptReportsOfABackup
from wildintel_zooniverse.modules.backup.infrastructure.zip_files import ZipArchives
from wildintel_zooniverse.modules.reports.domain.ports import ReportsService
from wildintel_zooniverse.modules.settings.domain.ports import SettingsService
from wildintel_zooniverse.shared.version import current_version


class BackupProvider(Provider):
    scope = Scope.APP

    @provide
    def backups(self, reports: ReportsService, settings: SettingsService) -> BackupService:
        return BackupUseCases(
            ZipArchives(), {"configs": KeptConfigsOfABackup(settings), "reports": KeptReportsOfABackup(reports)},
            app_version=current_version, now=datetime.now,
        )
