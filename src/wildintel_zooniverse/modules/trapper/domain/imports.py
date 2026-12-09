# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The rules of importing an export's observation CSVs into Trapper — wildintel-tools' export --upload, with its own
options: only expert classifications (rows with classificationMethod=human, which Trapper turns into new observations of
each _id, replacing the media's previous ones), no AI classifications, no bounding boxes, not approved unless asked."""
from __future__ import annotations

import re
from collections import Counter


def unknown_species(names: Counter, catalog: set[str]) -> Counter:
    """The scientific names, with their rows, that aren't in the catalog: Trapper's import rejects them (and, when it
    doesn't say so properly, answers a 500)."""
    return Counter({name: n for name, n in names.items() if name and name not in catalog})


def short_error(exc: Exception) -> str:
    """The error as one readable line: Trapper's unhandled errors come as a
    whole HTML page."""
    text = str(exc)
    if "<html" in text.lower() or "<!doctype" in text.lower():
        status = re.search(r"status (\d+)", text)
        return (f"Trapper failed with an internal error{f' (HTTP {status[1]})' if status else ''}, not a validation "
                "message — usually a row it can't handle, e.g. a scientificName missing from the project's species. "
                "Check the CSV and Trapper's log.")
    return text if len(text) <= 500 else text[:500] + "…"


def timeout_detail(seconds: int) -> str:
    """Trapper imports a file before it answers: when it takes longer than
    the timeout the app gives up waiting, but Trapper keeps going."""
    return (f"Trapper didn't answer within {seconds} s. It may still be importing the file: check the observations "
            "in Trapper before importing it again — or raise the import timeout in the settings.")
