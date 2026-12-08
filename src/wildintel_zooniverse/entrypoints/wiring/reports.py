"""Puts the reports together (modules.reports)."""
from __future__ import annotations

from dishka import Provider, Scope, provide

from wildintel_zooniverse.core import config
from wildintel_zooniverse.modules.reports.application.use_cases import ReportsUseCases
from wildintel_zooniverse.modules.reports.domain.ports import ReportsService
from wildintel_zooniverse.modules.reports.infrastructure.report_files import ReportFiles


class ReportsProvider(Provider):
    scope = Scope.APP

    @provide
    def reports(self) -> ReportsService:
        return ReportsUseCases(ReportFiles(lambda: config.get_reports_dir()))
