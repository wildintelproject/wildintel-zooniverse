# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The reports as a backup holds them, taken from and given to their module through its contract."""
from __future__ import annotations

from collections.abc import Callable
from typing import cast

from wildintel_zooniverse.shared.documents import Document
from wildintel_zooniverse.modules.reports.domain.records import Report
from wildintel_zooniverse.modules.backup.domain.archive import BackupError
from wildintel_zooniverse.modules.backup.domain.ports import Kept
from wildintel_zooniverse.modules.reports.domain.ports import ReportsService


class KeptReportsOfABackup(Kept):
    """The reports."""

    def __init__(self, reports: ReportsService) -> None:
        """Builds it.

        Args:
            reports: The reports.
        """
        self._reports = reports

    def all(self) -> dict[str, Document]:
        """See ``Kept.all``."""
        return {summary["id"]: cast(Document, self._reports.read(summary["id"])) for summary in self._reports.list() if summary.get("id")}

    def name(self, item_id: str, content: Document) -> str:
        """See ``Kept.name``."""
        return item_id

    def check(self, item_id: str, content: Document) -> None:
        """See ``Kept.check``."""
        try:
            if content.get("id") != item_id:
                raise ValueError("its id is not the one of its file")
            self._reports.check(cast(Report, content))
        except ValueError as exc:
            raise BackupError(f"A report of that backup is not valid ({item_id}): {exc}") from exc

    def put(self, item_id: str, content: Document) -> Callable[[], None]:
        """See ``Kept.put``."""
        before = self.all().get(item_id)
        self._reports.put(cast(Report, content))

        def undo() -> None:
            if before is None:
                self._reports.delete(item_id)
            else:
                self._reports.put(cast(Report, before))

        return undo
