"""The reports as a backup holds them, taken from and given to their module through its contract."""
from __future__ import annotations

from collections.abc import Callable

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

    def all(self) -> dict[str, dict]:
        """See ``Kept.all``."""
        return {summary["id"]: self._reports.read(summary["id"]) for summary in self._reports.list() if summary.get("id")}

    def name(self, item_id: str, content: dict) -> str:
        """See ``Kept.name``."""
        return item_id

    def check(self, item_id: str, content: dict) -> None:
        """See ``Kept.check``."""
        try:
            if content.get("id") != item_id:
                raise ValueError("its id is not the one of its file")
            self._reports.check(content)
        except ValueError as exc:
            raise BackupError(f"A report of that backup is not valid ({item_id}): {exc}") from exc

    def put(self, item_id: str, content: dict) -> Callable[[], None]:
        """See ``Kept.put``."""
        before = self.all().get(item_id)
        self._reports.put(content)

        def undo() -> None:
            if before is None:
                self._reports.delete(item_id)
            else:
                self._reports.put(before)

        return undo
