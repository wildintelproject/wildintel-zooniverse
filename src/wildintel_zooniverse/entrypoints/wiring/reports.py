# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Puts the reports together (modules.reports)."""
from __future__ import annotations

from dishka import Provider, Scope, provide

from wildintel_zooniverse.modules.reports.application.use_cases import ReportsUseCases
from wildintel_zooniverse.modules.reports.domain.ports import ReportsService
from wildintel_zooniverse.modules.reports.infrastructure.report_files import ReportFiles
from wildintel_zooniverse.shared import folders


class ReportsProvider(Provider):
    scope = Scope.APP

    @provide
    def reports(self) -> ReportsService:
        return ReportsUseCases(ReportFiles(lambda: folders.get_reports_dir()))
