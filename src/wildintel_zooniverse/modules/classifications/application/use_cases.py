# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The use cases of the classifications: the run of an export (see domain.export for its rules)."""
from __future__ import annotations

import csv
import logging
import threading
import time
from collections.abc import Callable, Generator, Iterator
from datetime import datetime
from pathlib import Path

from wildintel_zooniverse.modules.trapper.domain.selection import TrapperSource
from wildintel_zooniverse.modules.classifications.domain.records import ExportEvent, ExportState
from wildintel_zooniverse.modules.classifications.domain import export as rules
from wildintel_zooniverse.modules.classifications.domain import registry
from wildintel_zooniverse.modules.classifications.domain.ports import (
    ClassificationsExportService, Downloads, ExportFiles, TrapperObservations, ZooniverseExports,
)
from wildintel_zooniverse.modules.settings.domain.ports import SettingsService
from wildintel_zooniverse.modules.zooniverse.domain.errors import ZooniverseNetworkFailed
from wildintel_zooniverse.modules.zooniverse.domain.records import ClassificationsExport

logger = logging.getLogger(__name__)

# How long to wait for a new classifications export — Zooniverse queues
# them, and big workflows have taken hours.
EXPORT_TIMEOUT_S = 6 * 60 * 60
EXPORT_POLL_S = 5
# Seconds between "still generating" events: they keep the response (and
# whatever proxy or browser sits on it) from going idle for hours.
EXPORT_HEARTBEAT_S = 30
# Failed lookups in a row while waiting before giving up — a lost login or a
# dead connection, not a hiccup.
EXPORT_MAX_POLL_ERRORS = 5
# Progress events every this many export rows / subjects.
ROWS_EVERY = 5000
SUBJECTS_EVERY = 500


def _address_of(export: ClassificationsExport) -> str:
    """Where an export that has its file is downloaded from. Zooniverse saying there is a file and giving no address is an
    answer to ask again, not something to stop the program for."""
    url = export["url"]
    if not url:
        raise ZooniverseNetworkFailed("Zooniverse says the classifications export is ready but gave no address for it — try again.")
    return url


class ClassificationsExportUseCases(ClassificationsExportService):
    def __init__(
        self, zooniverse: ZooniverseExports, trapper: TrapperObservations, downloads: Downloads, files: ExportFiles,
        settings: SettingsService, documents_dir: Callable[[], Path],
        now: Callable[[], datetime] = datetime.now,
    ) -> None:
        self._zooniverse, self._trapper, self._downloads, self._files = zooniverse, trapper, downloads, files
        self._settings, self._documents_dir, self._now = settings, documents_dir, now

    def default_output_dir(self) -> Path:
        saved = (self._settings.load().ZOONIVERSE.export_output_dir or "").strip()
        return Path(saved).expanduser() if saved else self._documents_dir() / "exports"

    def export_stream(
        self, zooniverse: tuple[str, str], workflow_id: int, trapper: TrapperSource, output_dir: Path, *,
        regenerate: bool = False, save_zoo_annotations: bool = True, save_raw_export: bool = False,
        classified_by: str | None = None, max_file_size_mb: float | None = None,
    ) -> Generator[ExportEvent, None, None]:
        zoo = self._settings.load().ZOONIVERSE
        classified_by = classified_by or zoo.export_classified_by
        max_file_size_mb = max_file_size_mb if max_file_size_mb is not None else zoo.export_max_file_size_mb

        extractor, voter = registry.extractor_and_voter(workflow_id)
        workflow = self._zooniverse.workflow_name(zooniverse, workflow_id)
        observations_stream = self._trapper.by_deployment(trapper)
        self._files.make_folder(output_dir)
        logger.info("Exporting workflow %s (%s) against Trapper collection %s into %s (regenerate=%s)",
                    workflow_id, workflow, trapper.selection.collection.pk, output_dir, regenerate)
        cancel = threading.Event()
        stamp = self._now().strftime("%Y%m%d-%H%M%S")
        sel = trapper.selection
        run_dir = output_dir / f"wf{workflow_id}_cp{sel.classification_project.pk}_col{sel.collection.pk}_{stamp}"

        def export_url() -> Iterator[ExportState | str]:
            """The events while the export is found (or made), then its URL."""
            current = self._zooniverse.latest(zooniverse, workflow_id)
            if not (regenerate or current is None) and rules.has_file(current):
                # Zooniverse's "state" isn't trusted: a file there is the export.
                yield {"type": "export", "state": "ready", "updated_at": rules.file_date_of(current)}
                yield _address_of(current)
                return

            previous = current
            # A request made less than a day ago is waited for, not repeated —
            # Zooniverse wouldn't take another. An older one that never finished
            # is asked again.
            if current is None or not (current["pending"] and rules.recent(current, self._zooniverse.cooldown_s)):
                self._zooniverse.generate(zooniverse, workflow_id)
            yield {"type": "export", "state": "generating", "updated_at": None}
            started = time.monotonic()
            deadline = started + EXPORT_TIMEOUT_S
            last_beat = started
            errors = 0
            while True:
                try:
                    current = self._zooniverse.latest(zooniverse, workflow_id, strict=True)
                    errors = 0
                except Exception as exc:
                    errors += 1
                    logger.warning("Looking up the export failed (%d/%d): %s", errors, EXPORT_MAX_POLL_ERRORS, exc)
                    if errors >= EXPORT_MAX_POLL_ERRORS:
                        raise
                    current = None
                if current and rules.has_file(current) and rules.is_newer(current, previous):
                    break
                now = time.monotonic()
                if now > deadline:
                    raise TimeoutError(f"Zooniverse didn't have the export ready in {EXPORT_TIMEOUT_S // 3600} hours — try again later.")
                if now - last_beat >= EXPORT_HEARTBEAT_S:
                    last_beat = now
                    yield {"type": "export", "state": "generating", "updated_at": None}
                if cancel.wait(EXPORT_POLL_S):
                    return
            yield {"type": "export", "state": "ready", "updated_at": rules.file_date_of(current)}
            yield _address_of(current)

        def events() -> Generator[ExportEvent, None, None]:
            url = None
            for item in export_url():
                if isinstance(item, str):
                    url = item
                else:
                    yield item

            # 1. The classifications, grouped by subject a chunk of rows at a
            # time — progress in between.
            subjects: dict[int, rules.SubjectClassifications] = {}
            rows = 0
            downloaded = 0
            raw_path = run_dir / f"zooniverse_classifications_wf{workflow_id}_{stamp}.csv"
            raw = None
            if save_raw_export:
                self._files.make_folder(run_dir)
                raw = self._files.open_text(raw_path)
            completed = False
            try:
                if url is None:
                    return  # export_url ends with it, unless it was stopped while waiting
                with self._downloads.lines(url) as (total, received):

                    def lines() -> Iterator[str]:
                        nonlocal downloaded
                        for line in received:
                            downloaded += len(line.encode("utf-8")) + 1
                            if raw:
                                raw.write(line + "\n")
                            yield line

                    chunk: list[dict[str, str]] = []
                    for row in csv.DictReader(lines()):
                        chunk.append(row)
                        rows += 1
                        if len(chunk) >= ROWS_EVERY:
                            rules.merge(subjects, rules.group_rows(chunk, workflow_id))
                            chunk = []
                            yield {"type": "classifications", "rows": rows, "bytes": downloaded, "total_bytes": total}
                    rules.merge(subjects, rules.group_rows(chunk, workflow_id))
                completed = True
            finally:
                if raw:
                    raw.close()
                    if not completed:
                        # Stopped or failed midway: a half file isn't kept.
                        self._files.discard(raw_path)
            yield {"type": "classifications_done", "rows": rows, "subjects": len(subjects)}

            # 2. Trapper's observations.
            yield {"type": "trapper", "total": len(trapper.selection.deployments)}
            observations: dict[int, list[int]] = {}
            for deployment_id, by_media in observations_stream:
                for media_id, ids in by_media.items():
                    observations[media_id] = list(dict.fromkeys(observations.get(media_id, []) + ids))
                yield {"type": "deployment", "deployment_id": deployment_id, "media": len(by_media),
                       "observations": sum(len(ids) for ids in by_media.values())}

            # 3. Voting.
            yield {"type": "subjects", "total": len(subjects)}
            votes = rules.Votes()
            for done in rules.vote(subjects, observations, extractor, voter, classified_by, votes, SUBJECTS_EVERY):
                yield {"type": "progress", "done": done}
            yield {"type": "progress", "done": len(subjects)}
            counts, samples, csv_rows, raw_rows = votes.counts, votes.samples, votes.csv_rows, votes.raw_rows

            # 4. The files.
            path = run_dir / f"observations_wf{workflow_id}_cp{sel.classification_project.pk}_col{sel.collection.pk}_{stamp}.csv"
            if csv_rows or raw is not None:
                self._files.make_folder(run_dir)
            files = [
                self._files.write_csv(dest, chunk, rules.CSV_FIELDS)
                for dest, chunk in rules.csv_files(csv_rows, path, rules.CSV_FIELDS, max_file_size_mb)
            ] if csv_rows else []
            logger.info("Workflow %s exported: %d of %d subjects, %d CSV rows in %d file(s) — skipped %s",
                        workflow_id, counts["exported"], len(subjects), len(csv_rows), len(files),
                        {r: counts[r] for r in rules.SKIP_REASONS if counts[r]})
            zoo_file = None
            if save_zoo_annotations and raw_rows:
                zoo_file = self._files.write_csv(path.with_name(f"zoo_annotations_{path.name}"), raw_rows, rules.ZOO_CSV_FIELDS)

            yield {
                "type": "done",
                "workflow": {"id": workflow_id, "name": workflow},
                "subjects": len(subjects), "trapper_media": len(observations), "exported": counts["exported"],
                "observations": counts["observations"], "rows": len(csv_rows), "merged_subjects": votes.merged,
                "skipped": {reason: counts[reason] for reason in rules.SKIP_REASONS},
                "samples": {reason: samples[reason] for reason in rules.SKIP_REASONS if samples[reason]},
                "files": files, "zoo_annotations_file": zoo_file,
                "raw_export_file": {"path": str(raw_path), "bytes": self._files.size(raw_path)} if save_raw_export else None,
                "output_dir": str(output_dir), "run_dir": str(run_dir) if self._files.is_folder(run_dir) else None,
                "trapper_import_url": trapper.url.rstrip("/") + "/media_classification/classification/import/",
            }

        def guarded() -> Generator[ExportEvent, None, None]:
            try:
                yield from events()
            finally:
                cancel.set()

        return guarded()
