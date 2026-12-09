# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The rules of the export of a workflow's classifications as Trapper observations — the CSV half of wildintel-tools'
export (TrapperZooniverseConnector.upload_annotations):

1. The rows of Zooniverse's classifications export are grouped by subject. A subject's Trapper media id comes from its
   metadata (inside the export's subject_data): its Filename/image_name prefix, or external_id — wildintel-tools only
   read the file name, so older uploads, named after the original file, were skipped.
2. Each subject's classifications go through the workflow's extractor and voter — its observations — and each goes into
   the CSV once, with the media's _id: Trapper's id for the media's classification. Trapper's import creates one new
   observation per row of an _id (replacing the ones it had), so a media ends up with as many observations as the
   volunteers voted, whatever it had before. Subjects of the same media (uploaded twice) vote together, once.
3. The CSV is split into _part001, _part002… files when bigger than the configured size.

Subjects whose media isn't in the Trapper selection are skipped: a workflow's export has every subject set's.
"""
from __future__ import annotations

import csv
import io
import json
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from wildintel_zooniverse.modules.classifications.domain.records import Row
from wildintel_zooniverse.modules.classifications.domain.models import Opinions
from wildintel_zooniverse.modules.zooniverse.domain.records import ClassificationsExport
from wildintel_zooniverse.modules.trapper.domain.selection import TrapperSelection
from wildintel_zooniverse.modules.classifications.domain.models import ClassificationInfo
from wildintel_zooniverse.modules.zooniverse.domain.subjects import media_id_of

# wildintel-tools' own columns — the ones Trapper's import reads.
CSV_FIELDS = ["observationType", "scientificName", "classificationProbability", "count", "classifiedBy", "classificationMethod", "observationComments", "_id"]
ZOO_CSV_FIELDS = ["subject_id", "k_majority", "scientific_name", "answers"]
# Subject ids kept per kind of skipped subject, for the report.
SAMPLE_SIZE = 200

SKIP_REASONS = ("not_in_trapper", "no_media_id", "no_valid_classifications", "no_decision")


@dataclass
class TrapperSource:
    """Where in Trapper the media of the export are."""
    url: str
    username: str
    password: str
    selection: TrapperSelection


def parse_subject_ids(value: str | None) -> list[int]:
    """wildintel-tools' own (_parse_subject_ids): "123", "123,456",
    "[123, 456]"…"""
    v = (value or "").strip()
    if not v:
        return []
    if "," in v:
        parts = [p.strip() for p in v.split(",") if p.strip()]
    elif v.startswith("[") and v.endswith("]"):
        try:
            parts = [str(x).strip() for x in json.loads(v.replace("'", '"'))]
        except json.JSONDecodeError:
            parts = [v.strip("[] \t\n'\"")]
    else:
        parts = [v]
    ids = []
    for p in parts:
        digits = p if p.isdigit() else "".join(ch for ch in p if ch.isdigit())
        if digits:
            ids.append(int(digits))
    return ids


def _load_json(value: str | None, default):
    if not value:
        return default
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        try:
            return json.loads(value.replace("'", '"'))
        except json.JSONDecodeError:
            return default




@dataclass
class SubjectClassifications:
    media_id: int | None
    classifications: list[ClassificationInfo]


def group_rows(rows: Iterable[Mapping[str, str]], workflow_id: int) -> dict[int, SubjectClassifications]:
    """The export's rows, grouped by subject — wildintel-tools'
    AnnotationsComponent.get_by_workflow."""
    subjects: dict[int, SubjectClassifications] = {}
    for row in rows:
        if row.get("workflow_id") and str(row["workflow_id"]) != str(workflow_id):
            continue
        subject_data = _load_json(row.get("subject_data"), {})
        annotations = _load_json(row.get("annotations"), [])
        for sid in parse_subject_ids(row.get("subject_ids")):
            data = subject_data.get(str(sid)) or {}
            retired = (data.get("retired") or {}).get("retirement_reason") if isinstance(data.get("retired"), dict) else None
            name = next((data[k] for k in ("filename", "Filename", "file_name", "name", "display_name") if data.get(k)), None)
            entry = subjects.get(sid)
            if entry is None:
                entry = subjects[sid] = SubjectClassifications(media_id_of(data), [])
            entry.classifications.append(ClassificationInfo(
                classification_id=row.get("classification_id"), user_name=row.get("user_name"),
                user_id=row.get("user_id"), subject_name=name, retired=retired is not None, created_at=row.get("created_at") or None,
                retirement_reason=retired, annotations=annotations if isinstance(annotations, list) else [], sid=sid,
            ))
    return subjects


def merge(subjects: dict[int, SubjectClassifications], more: dict[int, SubjectClassifications]) -> None:
    for sid, entry in more.items():
        current = subjects.get(sid)
        if current is None:
            subjects[sid] = entry
        else:
            current.classifications.extend(entry.classifications)
            current.media_id = current.media_id or entry.media_id


def rows_per_file(rows: list[Row], fields: list[str], max_size_mb: float) -> int:
    """How many rows fit in max_size_mb (wildintel-tools' own estimate: bytes per row from a sample of 200)."""
    sample = rows[: min(200, len(rows))]
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fields)
    writer.writeheader()
    writer.writerows(sample)
    text = buf.getvalue()
    header_bytes = len(text.split("\n")[0].encode("utf-8")) + 1
    bytes_per_row = (len(text.encode("utf-8")) - header_bytes) / len(sample)
    rows_per_chunk = max(1, int((max_size_mb * 1024 * 1024 - header_bytes) / bytes_per_row))
    return rows_per_chunk


def csv_files(rows: list[Row], path: Path, fields: list[str], max_size_mb: float | None) -> list[tuple[Path, list[Row]]]:
    """The files the rows go into: path itself, or path_part001.csv, _part002… when they'd be bigger than max_size_mb."""
    if not rows or max_size_mb is None:
        return [(path, rows)]
    per_file = rows_per_file(rows, fields, max_size_mb)
    if len(rows) <= per_file:
        return [(path, rows)]
    return [
        (path.with_name(f"{path.stem}_part{i:03d}{path.suffix}"), rows[start:start + per_file])
        for i, start in enumerate(range(0, len(rows), per_file), start=1)
    ]


def observation_rows(decisions, observation_ids: list[int], classified_by: str) -> list[Row]:
    """Each voted observation once, with the media's _id: Trapper's import
    makes a new observation of every row, so a media gets as many as were
    voted — however many (boxes, observations) it had in Trapper. The ids
    are deduplicated: a media's observations all carry the same _id."""
    observation_ids = list(dict.fromkeys(observation_ids))
    return [
        {
            "observationType": d.observationType, "scientificName": d.scientificName,
            "classificationProbability": d.classificationProbability, "count": d.count,
            "classifiedBy": classified_by, "classificationMethod": "human",
            "observationComments": d.observationComments, "_id": obs_id,
        }
        for d in decisions for obs_id in observation_ids
    ]


def zoo_rows(extracted: list[Opinions]) -> list[Row]:
    return [
        {"subject_id": sid, "k_majority": k, "scientific_name": name,
         "answers": json.dumps(answers) if isinstance(answers, dict) else str(answers)}
        for k, sid, choices in extracted for name, answers in choices
    ]


def has_file(export: ClassificationsExport | None) -> bool:
    """Whether the export can be downloaded: its file is there (or, with no
    way to tell, Zooniverse says it's done)."""
    return bool(export and export.get("url") and (export.get("file_date") or not export["pending"]))


def file_date_of(export: ClassificationsExport) -> str | None:
    return export.get("file_date") or export["updated_at"]


def recent(export: ClassificationsExport, cooldown_s: int) -> bool:
    """Whether the export was requested less than Zooniverse's cooldown ago."""
    try:
        requested = datetime.fromisoformat((export["updated_at"] or "").replace("Z", "+00:00"))
    except (AttributeError, KeyError, ValueError):
        return False
    return (datetime.now(timezone.utc) - requested).total_seconds() < cooldown_s


def is_newer(current: ClassificationsExport, previous: ClassificationsExport | None) -> bool:
    """Whether the export is a new one, not the `previous` file again: its
    file was made at another time, or Zooniverse finished it since."""
    if previous is None or not has_file(previous):
        return True
    if current.get("file_date") and current["file_date"] != previous.get("file_date"):
        return True
    return not current["pending"] and current["updated_at"] != previous["updated_at"]


@dataclass
class Votes:
    """What voting every subject gave."""
    counts: Counter = field(default_factory=Counter)
    samples: dict[str, list[int]] = field(default_factory=lambda: defaultdict(list))
    csv_rows: list[Row] = field(default_factory=list)
    raw_rows: list[Row] = field(default_factory=list)
    merged: int = 0


def vote(subjects: dict[int, SubjectClassifications], observations: dict[int, list[int]], extractor, voter,
         classified_by: str, votes: Votes, every: int) -> Iterator[int]:
    """Votes each subject into `votes`, giving how many are done every `every` subjects."""
    counts, samples, csv_rows, raw_rows = votes.counts, votes.samples, votes.csv_rows, votes.raw_rows
    # Subjects of the same media (uploaded twice) vote together, once.
    by_media: dict[int, list[int]] = defaultdict(list)
    for sid, entry in sorted(subjects.items()):
        if entry.media_id is not None:
            by_media[entry.media_id].append(sid)
    votes.merged = sum(len(sids) - 1 for sids in by_media.values())
    done = 0
    for sid, entry in sorted(subjects.items()):
        done += 1
        sids = [sid]
        if entry.media_id is not None:
            sids = by_media[entry.media_id]
            if sid != sids[0]:
                continue  # voted with the media's first subject
        reason = None
        if entry.media_id is None:
            reason = "no_media_id"
        elif entry.media_id not in observations:
            reason = "not_in_trapper"
        else:
            classifications = [c for s_ in sids for c in subjects[s_].classifications]
            extracted = extractor.run(classifications)
            decisions = voter.run(extracted) if extracted else None
            if not extracted:
                reason = "no_valid_classifications"
            elif not decisions:
                reason = "no_decision"
            else:
                csv_rows.extend(observation_rows(decisions, observations[entry.media_id], classified_by))
                raw_rows.extend(zoo_rows(extracted))
                counts["exported"] += len(sids)
                counts["observations"] += len(decisions)
        if reason:
            counts[reason] += len(sids)
            for s_ in sids:
                if len(samples[reason]) < SAMPLE_SIZE:
                    samples[reason].append(s_)
        if done % every == 0:
            yield done
