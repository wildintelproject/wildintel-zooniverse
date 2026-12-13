# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Validation & audit of a Zooniverse subject set — wildintel-tools'
check-subject-set, check-missing-media, check-duplicated-media,
check-unmatched-subjects and check_metadata, in two phases: the subject set
on its own, then compared with Trapper (reusing the subjects the first
listed, if this server still has them). Its subjects are read straight
from Zooniverse, not from a subjects export CSV.

On its own, the subject set is checked for:
  - unmatched subjects: no Trapper media id can be read from their
    metadata (external_id or origin, "…:media:<id>", or the Filename's
    "<media id>_x_…" prefix of older uploads),
  - duplicated media: a media id in more than one subject,
  - metadata issues: a required field missing — and, compared with Trapper,
    a field that isn't what an upload would set (image_name aside, as
    wildintel-tools does: older uploads named it differently).

Compared with a Trapper collection (its selection and criteria, as for an
upload), also for:
  - missing media: images an upload would send that aren't in it,
  - extra media: images in it an upload wouldn't send,
with the expected/uploaded/missing counts per deployment."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from wildintel_zooniverse.modules.validation.domain.records import DeploymentCounts, ExpectedImage, MediaSubjects, MetadataIssue, Report
from wildintel_zooniverse.modules.zooniverse.domain.records import SubjectSetInfo
from wildintel_zooniverse.modules.trapper.domain.selection import TrapperSelection
from wildintel_zooniverse.shared.sampling import UploadCriteria
from wildintel_zooniverse.modules.zooniverse.domain.subjects import trapper_metadata

# wildintel-tools' own.
REQUIRED_METADATA_FIELDS = ("external_id", "preview", "link", "thumbnail", "origin", "license", "image_name")


def metadata_issues(metadata: Mapping[str, object], media_id: int | None, trapper_url: str | None) -> list[str]:
    issues = []
    missing = [f for f in REQUIRED_METADATA_FIELDS if not metadata.get(f)]
    if missing:
        issues.append(f"missing fields: {', '.join(missing)}")
    if media_id is not None and trapper_url:
        for field, expected in trapper_metadata(trapper_url, media_id, "").items():
            if field != "image_name" and metadata.get(field, "") != expected:
                issues.append(f"{field}: expected '{expected}', got '{metadata.get(field, '')}'")
    return issues


@dataclass
class TrapperComparison:
    """The Trapper images a subject set is compared with."""
    url: str
    username: str
    password: str
    selection: TrapperSelection
    criteria: UploadCriteria


def report_of(
    subject_set: SubjectSetInfo, subjects: int, by_media: dict[int, list[int]], unmatched: list[int],
    issues: list[MetadataIssue], expected: dict[int, ExpectedImage] | None, deployment_ids: list[str],
) -> Report:
    report: Report = {
        "type": "report",
        "subject_set": {"id": subject_set["id"], "name": subject_set["display_name"]},
        "subjects": subjects,
        "media": len(by_media),
        # wildintel-tools' uploaded_media: every Trapper image in the subject
        # set, with its subject(s).
        "uploaded": [{"media_id": m, "subject_ids": s} for m, s in sorted(by_media.items())],
        "duplicated": [{"media_id": m, "subject_ids": s} for m, s in sorted(by_media.items()) if len(s) > 1],
        "unmatched": sorted(unmatched),
        "metadata_issues": sorted(issues, key=lambda i: i["subject_id"]),
        "compared": expected is not None,
    }
    if expected is None:
        return report
    missing = [expected[m] for m in sorted(expected.keys() - by_media.keys())]
    extra: list[MediaSubjects] = [{"media_id": m, "subject_ids": by_media[m]} for m in sorted(by_media.keys() - expected.keys())]
    per_deployment: dict[str, DeploymentCounts] = {
        d: {"deployment_id": d, "expected": 0, "uploaded": 0, "missing": 0} for d in deployment_ids
    }
    for image in expected.values():
        row = per_deployment[image["deployment_id"]]
        row["expected"] += 1
        if image["media_id"] in by_media:
            row["uploaded"] += 1
        else:
            row["missing"] += 1
    return {
        **report,
        "expected": len(expected),
        "missing": missing,
        "extra": extra,
        # In the selection's order.
        "deployments": list(per_deployment.values()),
    }
