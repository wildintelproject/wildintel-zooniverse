# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The contract of the reports (ReportsService), what it refuses, and its port: where they are kept."""
from __future__ import annotations

import builtins
from abc import ABC, abstractmethod

from wildintel_zooniverse.modules.reports.domain.records import Report, ReportSummary
from wildintel_zooniverse.modules.reports.domain.report import Recorder


class ReportError(ValueError):
    """A report that isn't there, or isn't a report's id — reported to the user."""


class BadFormat(ValueError):
    """A format a report can't be had as: it is json or csv."""


class ReportsService(ABC):
    """All that the module of the reports offers."""

    @abstractmethod
    def save_run(self, recorder: Recorder) -> str | None:
        """Keeps the report of a run, and gives its id. None if the run never got going or the report couldn't be
        written: it never raises, since a report mustn't break the run it comes from."""

    @abstractmethod
    def save(self, report: Report) -> str:
        """Keeps a report under a new id, which is returned and set in it. Raises OSError if it can't be written."""

    @abstractmethod
    def check(self, report: Report) -> None:
        """Says whether something is a report that can be kept, without keeping it. Raises ReportError if not."""

    @abstractmethod
    def put(self, report: Report) -> None:
        """Keeps a report under the id it has, over the one with it: for what comes from a backup. Raises
        ReportError (it is not a report) or OSError."""

    @abstractmethod
    def list(self) -> builtins.list[ReportSummary]:
        """What each report says of itself, newest first — without its entries."""

    @abstractmethod
    def read(self, report_id: str) -> Report:
        """A report, whole. Raises ReportError: it isn't a report's id, or there is none."""

    @abstractmethod
    def as_file(self, report_id: str, fmt: str) -> tuple[str, str]:
        """A report to download, as ``json`` (itself) or ``csv`` (a row per entry): the body and its media type.
        Raises ReportError (no such report) or BadFormat."""

    @abstractmethod
    def delete(self, report_id: str) -> None:
        """Removes a report. Raises ReportError if there is none."""

    @abstractmethod
    def delete_older_than(self, days: int) -> int:
        """Removes the reports older than `days` days, and says how many."""


class KeptReports(ABC):
    """Where the reports are kept."""

    @abstractmethod
    def keep(self, report: Report) -> str:
        """Writes a report under a new id, never over another; the id is returned and set in it."""

    @abstractmethod
    def put(self, report: Report) -> None:
        """Writes a report under its own id, whole or not at all."""

    @abstractmethod
    def read(self, report_id: str) -> Report:
        """The report of that id. Raises ReportError if there is none."""

    @abstractmethod
    def all(self) -> list[Report]:
        """Every report that can be read, newest first."""

    @abstractmethod
    def delete(self, report_id: str) -> None:
        """Removes it. Raises ReportError if there is none."""
