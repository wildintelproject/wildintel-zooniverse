# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The export's files on disk."""
from __future__ import annotations

import contextlib
import csv
from pathlib import Path
from typing import TextIO

from wildintel_zooniverse.modules.classifications.domain.records import Row, WrittenFile
from wildintel_zooniverse.modules.classifications.domain.ports import ExportFiles


class ExportFolders(ExportFiles):
    def make_folder(self, folder: Path) -> None:
        folder.mkdir(parents=True, exist_ok=True)

    def is_folder(self, path: Path) -> bool:
        return path.is_dir()

    def open_text(self, path: Path) -> TextIO:
        return path.open("w", encoding="utf-8", newline="")

    def discard(self, path: Path) -> None:
        path.unlink(missing_ok=True)
        with contextlib.suppress(OSError):
            path.parent.rmdir()

    def write_csv(self, path: Path, rows: list[Row], fields: list[str]) -> WrittenFile:
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        return {"path": str(path), "rows": len(rows), "bytes": path.stat().st_size}

    def size(self, path: Path) -> int:
        return path.stat().st_size
