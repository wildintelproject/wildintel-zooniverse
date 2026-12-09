# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""A report, as its JSON file holds it, and the events of the runs one is made from."""
from __future__ import annotations

from typing import NotRequired, TypedDict

from wildintel_zooniverse.modules.classifications.domain.records import ExportEvent
from wildintel_zooniverse.modules.metadata.domain.records import MetadataEvent
from wildintel_zooniverse.modules.upload.domain.records import UploadEvent
from wildintel_zooniverse.modules.validation.domain.records import ValidationEvent
from wildintel_zooniverse.modules.zooniverse.domain.records import DownloadEvent
from wildintel_zooniverse.shared.documents import Document

RunEvent = MetadataEvent | ValidationEvent | DownloadEvent | ExportEvent | UploadEvent


class Report(TypedDict):
    # given when it is kept
    id: NotRequired[str]
    kind: str
    title: str
    created_at: str
    finished_at: str
    # "done", "stopped" or "error"
    status: str
    error: NotRequired[str]
    parameters: Document
    totals: dict[str, int]
    outputs: dict[str, str]
    # the columns depend on the kind of run
    entries: list[Document]
    entries_total: int


class ReportSummary(TypedDict):
    """A report without its entries."""
    id: str
    kind: str
    title: str
    created_at: str
    finished_at: str
    status: str
    totals: dict[str, int]
    entries_total: int
