# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""What a report is: a record of what a run of the upload or of the Utils tasks (update metadata, validation, download
of subject sets, export of classifications) found and did.

    {"id", "kind": "upload" | "update_metadata" | "validation" | "download_subject_sets" | "export_classifications",
     "title", "created_at", "finished_at", "status": "done" | "stopped" | "error", "error"?,
     "parameters": {...}, "totals": {label: number}, "outputs": {label: text},
     "entries": [{...}, ...], "entries_total": N}

`parameters` says what was asked (never a password); `totals` are the counts the screen shows; `outputs` where
the run left its files; `entries` the rows worth keeping — the changes made, the problems found, the failures —
at most MAX_ENTRIES of them (`entries_total` counts them all). The same report gives the CSV.

A Recorder is fed the events of a run's stream, as they go by, and makes the report when the stream ends — also
when it is stopped or fails, so what was done up to then is kept."""
from __future__ import annotations

import csv
import io
import logging
import re
from datetime import datetime, timezone
from pathlib import PurePath
from collections.abc import Callable
from typing import Any, cast

from wildintel_zooniverse.modules.classifications.domain.records import ExportEvent
from wildintel_zooniverse.modules.metadata.domain.records import MetadataEvent
from wildintel_zooniverse.modules.reports.domain.records import Report, ReportSummary, RunEvent
from wildintel_zooniverse.modules.upload.domain.records import UploadEvent
from wildintel_zooniverse.modules.validation.domain.records import ValidationEvent
from wildintel_zooniverse.modules.zooniverse.domain.records import DownloadEvent
from wildintel_zooniverse.shared.documents import Document
from wildintel_zooniverse.modules.trapper.domain.selection import TrapperSelection

logger = logging.getLogger(__name__)

KINDS = ("upload", "update_metadata", "validation", "download_subject_sets", "export_classifications")
# Entries kept in a report — the counts cover them all. An upload keeps a row for each image, the manifest of the run.
MAX_ENTRIES = 20000
MAX_UPLOAD_ENTRIES = 200000

_ID = re.compile(r"^\d{8}-\d{6}_(upload|update_metadata|validation|download_subject_sets|export_classifications)(-\d+)?$")


def selection_parameters(selection: TrapperSelection) -> Document:
    """What a Trapper selection says of itself, for a report's parameters."""
    return {
        "trapper": selection.url, "research_project": selection.research_project.name,
        "classification_project": selection.classification_project.name, "collection": selection.collection.name,
        "deployments": len(selection.deployments), "all_deployments": selection.all_deployments,
    }


def lists_parameters(include: list[int] | None, exclude: list[int]) -> Document:
    """The subject lists of a run: how many ids in each."""
    return {"only_subjects": None if include is None else len(include), "never_subjects": len(exclude)}


class Recorder:
    """Collects a run's events into a report, which ReportsService.save_run keeps — once, when the run ends."""

    def __init__(self, kind: str, parameters: Document) -> None:
        # What takes in the events of each kind: every kind of KINDS has its handler, and one that has none cannot be made.
        handlers: dict[str, Callable[[Any], None]] = {
            "upload": self._feed_upload, "update_metadata": self._feed_update_metadata, "validation": self._feed_validation,
            "download_subject_sets": self._feed_download_subject_sets, "export_classifications": self._feed_export_classifications,
        }
        if kind not in KINDS or kind not in handlers:
            raise ValueError(f"There is no kind of report called {kind!r}.")
        self._handler = handlers[kind]
        self.kind = kind
        self.parameters = parameters
        self.created_at = datetime.now(timezone.utc)
        self.totals: dict[str, int] = {}
        self.outputs: dict[str, str] = {}
        self.entries: list[Document] = []
        self.entries_total = 0
        self.name = ""
        self.names: list[str] = []
        self.finished = False
        self.error: str | None = None
        self.events = 0
        self._counts: dict[str, int] = {}
        self._max_entries = MAX_UPLOAD_ENTRIES if kind == "upload" else MAX_ENTRIES

    # --- feeding

    def feed(self, event: RunEvent) -> None:
        """Takes in one event of the run's stream. Never raises: a report that can't be made mustn't stop the run."""
        try:
            self.events += 1
            self._handler(event)
        except Exception:  # pragma: no cover - defensive
            logger.warning("Could not record a %s event for the report", self.kind, exc_info=True)

    def fail(self, detail: str) -> None:
        self.error = detail

    def _entry(self, entry: Document) -> None:
        self.entries_total += 1
        if len(self.entries) < self._max_entries:
            self.entries.append(entry)

    def _feed_upload(self, event: UploadEvent) -> None:
        if event["type"] == "start":
            self.name = event["subject_set"]["name"]
            self.parameters["subject_set_exists"] = event["subject_set"]["exists"]
            self.parameters["subject_set_id"] = event["subject_set"]["id"]
            self.parameters["dry_run"] = event["dry_run"]
        elif event["type"] == "deployment":
            for key, total in (("images", "source_images"), ("candidates", "candidates"), ("sequences", "sequences"),
                               ("removed_middle", "removed_middle"), ("selected", "selected"), ("filtered_out", "filtered_out")):
                self.totals[total] = self.totals.get(total, 0) + cast(int, event.get(key, 0))
        elif event["type"] == "image":
            status = event["status"]
            self._counts[status] = self._counts.get(status, 0) + 1
            self._entry({
                "media_id": event["media_id"], "deployment_id": event["deployment_id"], "file_name": event["file_name"],
                "status": status, "reason": event.get("reason", ""), "step": event.get("step", ""),
                "subject_id": event.get("subject_id") or "", "detail": event.get("detail", ""),
            })
        elif event["type"] == "done":
            self.finished = True
            for key in ("uploaded", "skipped", "failed", "filtered_out"):
                self.totals[key] = cast(int, event.get(key, 0))

    def _feed_update_metadata(self, event: MetadataEvent) -> None:
        if event["type"] == "subjects":
            self.name = event.get("name", "")
            self.totals["subjects"] = event.get("total", 0)
        elif event["type"] == "subject":
            status = event["status"]
            self._counts[status] = self._counts.get(status, 0) + 1
            if status == "failed":
                self._entry({"subject_id": event["subject_id"], "media_id": event.get("media_id"), "status": status,
                             "field": "", "old": "", "new": "", "detail": event.get("detail", "")})
            else:
                for change in event.get("changes", []):
                    self._entry({"subject_id": event["subject_id"], "media_id": event.get("media_id"), "status": status,
                                 "field": change["field"], "old": change.get("old"), "new": change["new"], "detail": ""})
        elif event["type"] == "done":
            self.finished = True
            self.parameters["dry_run"] = event.get("dry_run", self.parameters.get("dry_run"))
            for key in ("unchanged", "unmatched", "not_found", "would_update", "updated", "failed", "filtered_out"):
                self.totals[key] = cast(int, event.get(key, 0))

    def _feed_validation(self, event: ValidationEvent) -> None:
        if event["type"] == "subjects":
            self.name = event.get("name", "")
        elif event["type"] == "report":
            self.name = self.name or event["subject_set"]["name"]
            t = self.totals
            t["subjects"], t["media"] = event["subjects"], event["media"]
            t["duplicated"], t["unmatched"] = len(event["duplicated"]), len(event["unmatched"])
            t["metadata_issues"] = len(event["metadata_issues"])
            for item in event["duplicated"]:
                self._entry({"issue": "duplicated image", "media_id": item["media_id"], "subject_ids": item["subject_ids"]})
            for subject_id in event["unmatched"]:
                self._entry({"issue": "no Trapper media id", "subject_ids": [subject_id]})
            for issue in event["metadata_issues"]:
                self._entry({"issue": "metadata", "media_id": issue.get("media_id"), "subject_ids": [issue["subject_id"]],
                             "detail": "; ".join(issue["issues"])})
            if event.get("compared"):
                self.parameters["compared"] = True
                t["expected"], t["missing"], t["extra"] = event["expected"], len(event["missing"]), len(event["extra"])
                for image in event["missing"]:
                    self._entry({"issue": "missing from the subject set", "media_id": image["media_id"],
                                 "deployment_id": image["deployment_id"], "detail": image["file_name"]})
                for item in event["extra"]:
                    self._entry({"issue": "not in the Trapper selection", "media_id": item["media_id"], "subject_ids": item["subject_ids"]})
        elif event["type"] == "done":
            self.finished = True

    def _feed_download_subject_sets(self, event: DownloadEvent) -> None:
        if event["type"] == "subject_set":
            self.names.append(event.get("name", ""))
            self.totals["images"] = self.totals.get("images", 0) + event.get("total", 0)
        elif event["type"] == "subject":
            self._counts[event["status"]] = self._counts.get(event["status"], 0) + 1
            if event["status"] == "failed":
                self._entry({"subject_set_id": event["subject_set_id"], "subject_id": event["subject_id"],
                             "file_name": event.get("file_name", ""), "detail": event.get("detail", "")})
        elif event["type"] == "done":
            self.finished = True
            for key in ("downloaded", "existing", "failed", "filtered_out"):
                self.totals[key] = cast(int, event.get(key, 0))
            self.outputs["folder"] = event.get("output_dir", "")

    def _feed_export_classifications(self, event: ExportEvent) -> None:
        if event["type"] == "done":
            self.finished = True
            self.name = event["workflow"]["name"]
            t = self.totals
            t["subjects"], t["images"], t["exported"] = event["subjects"], event["trapper_media"], event["exported"]
            t["observations"], t["rows"] = event["observations"], event["rows"]
            for reason, n in event["skipped"].items():
                t[f"skipped_{reason}"] = n
                if n:
                    self._entry({"kind": "not exported", "what": reason, "count": n,
                                 "detail": " ".join(str(i) for i in event.get("samples", {}).get(reason, [])[:10])})
            files = list(event["files"]) + [f for f in (event.get("zoo_annotations_file"), event.get("raw_export_file")) if f]
            for f in files:
                self._entry({"kind": "file", "what": PurePath(f["path"]).name, "count": f.get("rows", ""), "detail": f"{f['bytes']} bytes"})
            self.outputs["folder"] = event.get("run_dir") or event.get("output_dir") or ""

    # --- the report

    @property
    def started(self) -> bool:
        """Whether the run got going: one that never did leaves no report."""
        return self.events > 0 or bool(self.error)

    @property
    def status(self) -> str:
        return "error" if self.error else "done" if self.finished else "stopped"

    def title(self) -> str:
        if self.kind == "upload":
            return f"{'Dry run' if self.parameters.get('dry_run', True) else 'Upload'} of images — {self.name or 'subject set'}"
        if self.kind == "update_metadata":
            return f"{'Dry run' if self.parameters.get('dry_run', True) else 'Update'} of metadata — {self.name or 'subject set'}"
        if self.kind == "validation":
            return f"Validation{' against Trapper' if self.parameters.get('compared') else ''} — {self.name or 'subject set'}"
        if self.kind == "download_subject_sets":
            shown = ", ".join(self.names[:3]) + ("…" if len(self.names) > 3 else "")
            return f"Download of subject sets — {shown or 'no subject set'}"
        return f"Export of classifications — {self.name or 'workflow'}"

    def report(self) -> Report:
        totals = dict(self.totals)
        for status, n in self._counts.items():
            totals.setdefault(status, n)
        report: Report = {
            "kind": self.kind, "title": self.title(), "created_at": self.created_at.isoformat(),
            "finished_at": datetime.now(timezone.utc).isoformat(), "status": self.status,
            "parameters": self.parameters, "totals": totals, "outputs": self.outputs,
            "entries": self.entries, "entries_total": self.entries_total,
        }
        if self.error:
            report["error"] = self.error
        return report


def is_report_id(report_id: str) -> bool:
    return bool(_ID.match(report_id))


def summary(report: Report) -> ReportSummary:
    """What a report says of itself, without its entries."""
    return cast(ReportSummary, {k: report.get(k) for k in ("id", "kind", "title", "created_at", "finished_at", "status", "totals", "entries_total")})


def to_csv(report: Report) -> str:
    """One row per entry; the columns are the fields the entries have, in the order they first appear."""
    columns: list[str] = []
    for entry in report["entries"]:
        columns.extend(k for k in entry if k not in columns)
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(columns)
    for entry in report["entries"]:
        writer.writerow([" ".join(map(str, v)) if isinstance(v := entry.get(c, ""), list) else ("" if v is None else v) for c in columns])
    return out.getvalue()
