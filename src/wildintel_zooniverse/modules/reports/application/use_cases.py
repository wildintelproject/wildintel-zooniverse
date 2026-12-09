# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The use cases of the reports: the contract over where they are kept."""
from __future__ import annotations

import builtins
import json
import logging
from collections.abc import Callable
from datetime import datetime, timedelta, timezone

from wildintel_zooniverse.modules.reports.domain.records import Report, ReportSummary
from wildintel_zooniverse.modules.reports.domain import report as rules
from wildintel_zooniverse.modules.reports.domain.ports import BadFormat, KeptReports, ReportError, ReportsService

logger = logging.getLogger(__name__)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ReportsUseCases(ReportsService):
    def __init__(self, kept: KeptReports, now: Callable[[], datetime] = _utc_now) -> None:
        self._kept, self._now = kept, now

    def save_run(self, recorder: rules.Recorder) -> str | None:
        if not recorder.started:
            return None
        try:
            return self.save(recorder.report())
        except Exception:
            logger.warning("Could not save the report of a %s run", recorder.kind, exc_info=True)
            return None

    def save(self, report: Report) -> str:
        return self._kept.keep(report)

    def check(self, report: Report) -> None:
        report_id = report.get("id")
        if not isinstance(report_id, str):
            raise ReportError("A report needs an id.")
        self._check_id(report_id)
        if report.get("kind") not in rules.KINDS or not isinstance(report.get("created_at"), str) \
                or not isinstance(report.get("entries"), list):
            raise ReportError(f"The report '{report_id}' does not say what it is, when it was made or what it found.")

    def put(self, report: Report) -> None:
        self.check(report)
        self._kept.put(report)

    def list(self) -> builtins.list[ReportSummary]:
        return [rules.summary(r) for r in self._kept.all()]

    def read(self, report_id: str) -> Report:
        self._check_id(report_id)
        return self._kept.read(report_id)

    def as_file(self, report_id: str, fmt: str) -> tuple[str, str]:
        report = self.read(report_id)
        if fmt == "csv":
            return rules.to_csv(report), "text/csv; charset=utf-8"
        if fmt == "json":
            return json.dumps(report, indent=2, ensure_ascii=False), "application/json"
        raise BadFormat("The format is json or csv.")

    def delete(self, report_id: str) -> None:
        self._check_id(report_id)
        self._kept.delete(report_id)

    def delete_older_than(self, days: int) -> int:
        cutoff = self._now() - timedelta(days=days)
        gone = 0
        for item in self.list():
            try:
                if datetime.fromisoformat(item["created_at"]) < cutoff:
                    self.delete(item["id"])
                    gone += 1
            except (TypeError, ValueError):  # ReportError too
                continue
        return gone

    @staticmethod
    def _check_id(report_id: str) -> None:
        if not rules.is_report_id(report_id):
            raise ReportError(f"'{report_id}' isn't a report.")
