# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""What the web API of the reports module receives and answers: the models of its routes (#191)."""
from __future__ import annotations

from typing import Any, Optional

from wildintel_zooniverse.shared.answers import Answer


class ReportSummaryAnswer(Answer):
    """A report without its entries."""

    id: str
    kind: str
    title: str
    created_at: str
    finished_at: Optional[str] = None
    status: Optional[str] = None
    totals: Optional[dict[str, int]] = None
    entries_total: Optional[int] = None


class ReportAnswer(Answer):
    """A report: what a run did, entry by entry (the columns of an entry depend on the kind of run)."""

    id: Optional[str] = None
    kind: str
    title: str
    created_at: str
    finished_at: Optional[str] = None
    status: Optional[str] = None
    error: Optional[str] = None
    parameters: Optional[dict[str, Any]] = None
    totals: Optional[dict[str, int]] = None
    outputs: Optional[dict[str, str]] = None
    entries: list[dict[str, Any]]
    entries_total: Optional[int] = None
