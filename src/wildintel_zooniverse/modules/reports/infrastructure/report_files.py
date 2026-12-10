# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The reports as JSON files, one each, in a folder."""
from __future__ import annotations

import json
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

from wildintel_zooniverse.modules.reports.domain.records import Report
from wildintel_zooniverse.modules.reports.domain.ports import KeptReports, ReportError


class ReportFiles(KeptReports):
    def __init__(self, folder: Callable[[], Path]) -> None:
        """`folder` is asked each time: the user's folders aren't fixed when the app is put together."""
        self._folder = folder

    def keep(self, report: Report) -> str:
        root = self._folder()
        root.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")  # UTC, like the report's own dates: the ids sort by time even when the clocks change
        report_id, n = f"{stamp}_{report['kind']}", 1
        # The id is reserved by making its file, which fails if it is there: two reports ending in the same second can't take the same one.
        while True:
            try:
                (root / f"{report_id}.json").open("x").close()
                break
            except FileExistsError:
                n += 1
                report_id = f"{stamp}_{report['kind']}-{n}"
        report["id"] = report_id
        self.put(report)
        return report_id

    def put(self, report: Report) -> None:
        root = self._folder()
        root.mkdir(parents=True, exist_ok=True)
        tmp = root / f"{report['id']}.json.tmp"
        tmp.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(root / f"{report['id']}.json")

    def _path(self, report_id: str) -> Path:
        path = self._folder() / f"{report_id}.json"
        if not path.is_file():
            raise ReportError(f"There is no report '{report_id}'.")
        return path

    def read(self, report_id: str) -> Report:
        return json.loads(self._path(report_id).read_text(encoding="utf-8"))

    def all(self) -> list[Report]:
        root = self._folder()
        reports = []
        for path in sorted(root.glob("*.json"), reverse=True) if root.is_dir() else []:
            try:
                reports.append(json.loads(path.read_text(encoding="utf-8")))
            except (OSError, ValueError):
                continue
        return reports

    def delete(self, report_id: str) -> None:
        self._path(report_id).unlink()
