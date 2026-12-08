"""The CSV files to import, on disk."""
from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

from wildintel_zooniverse.modules.trapper.domain.ports import ImportFiles


class CsvImportFiles(ImportFiles):
    def is_csv(self, path: Path) -> bool:
        return path.suffix.lower() == ".csv" and path.is_file()

    def scientific_names(self, path: Path) -> Counter:
        with path.open(newline="", encoding="utf-8") as f:
            return Counter(row.get("scientificName") or "" for row in csv.DictReader(f))
