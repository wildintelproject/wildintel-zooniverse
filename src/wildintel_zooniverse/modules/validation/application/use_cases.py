# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The validation of a subject set (see domain.report for what is checked)."""
from __future__ import annotations

import logging
from collections import OrderedDict, defaultdict
from collections.abc import Generator
from typing import cast

from wildintel_zooniverse.modules.validation.domain.records import ExpectedImage, ListedMedia, MetadataIssue, ValidationEvent
from wildintel_zooniverse.modules.trapper.domain.ports import TrapperService
from wildintel_zooniverse.modules.validation.domain.ports import ValidationService
from wildintel_zooniverse.modules.validation.domain.report import TrapperComparison, metadata_issues, report_of
from wildintel_zooniverse.modules.zooniverse.domain.ports import ZooniverseService
from wildintel_zooniverse.modules.zooniverse.domain.subjects import media_id_of

logger = logging.getLogger(__name__)

# A "progress" event every this many subjects listed.
PROGRESS_EVERY = 100
# The last subject sets validated on their own whose subjects are kept, for the comparison with Trapper to start from.
KEPT_SUBJECT_SETS = 4


class ValidationUseCases(ValidationService):
    def __init__(self, zooniverse: ZooniverseService, trapper: TrapperService) -> None:
        self._zooniverse, self._trapper = zooniverse, trapper
        # with the subject count the subject set had: a list is reused only while the subject set is the same size
        self._listed: OrderedDict[int, tuple[int, list[ListedMedia]]] = OrderedDict()

    def _remember(self, subject_set_id: int, count: int, listed: list[ListedMedia]) -> None:
        self._listed[subject_set_id] = (count, listed)
        self._listed.move_to_end(subject_set_id)
        while len(self._listed) > KEPT_SUBJECT_SETS:
            self._listed.popitem(last=False)

    def validate_stream(
        self, zooniverse: tuple[str, str], subject_set_id: int, trapper: TrapperComparison | None = None,
    ) -> Generator[ValidationEvent, None, None]:
        subject_set = self._zooniverse.subject_set_info(*zooniverse, subject_set_id)
        selections = (
            self._trapper.selections_stream(trapper.url, trapper.username, trapper.password, trapper.selection, trapper.criteria)
            if trapper else None
        )

        def events() -> Generator[ValidationEvent, None, None]:
            # Compared with Trapper, the subjects the subject set's own validation
            # listed are reused (when this server still has them).
            kept = self._listed.get(subject_set_id) if trapper else None
            listed = kept[1] if kept and kept[0] == subject_set["subjects_count"] else None
            if listed is None:
                listed = []
                yield {"type": "subjects", "id": subject_set["id"], "name": subject_set["display_name"],
                       "total": subject_set["subjects_count"]}
                for subject in self._zooniverse.iter_subjects(*zooniverse, subject_set_id):
                    listed.append({"id": subject["id"], "media_id": media_id_of(subject["metadata"]), "metadata": subject["metadata"]})
                    if len(listed) % PROGRESS_EVERY == 0:
                        yield {"type": "progress", "phase": "subjects", "done": len(listed)}
                yield {"type": "progress", "phase": "subjects", "done": len(listed)}
                self._remember(subject_set_id, subject_set["subjects_count"], listed)

            by_media: dict[int, list[int]] = defaultdict(list)
            unmatched: list[int] = []
            issues: list[MetadataIssue] = []
            for entry in listed:
                if entry["media_id"] is None:
                    unmatched.append(entry["id"])
                else:
                    by_media[entry["media_id"]].append(entry["id"])
                found = metadata_issues(entry["metadata"], entry["media_id"], trapper.url if trapper else None)
                if found:
                    issues.append({"subject_id": entry["id"], "media_id": entry["media_id"], "issues": found})

            expected: dict[int, ExpectedImage] = {}
            deployment_ids: list[str] = []
            if selections is not None and trapper is not None:
                yield {"type": "trapper", "total": len(trapper.selection.deployments)}
                for deployment in selections:
                    yield {"type": "deployment", **deployment.summary()}
                    deployment_ids.append(deployment.deployment_id)
                    for image in deployment.selected:
                        # The selection's own deployment id — Trapper's media may
                        # spell it in another case.
                        media_id = cast(int, image.media_id)  # Trapper's are numbers
                        expected[media_id] = {
                            "media_id": media_id, "deployment_id": deployment.deployment_id, "file_name": image.file_name,
                        }

            report = report_of(subject_set, len(listed), by_media, unmatched, issues, expected if trapper else None, deployment_ids)
            logger.info(
                "Subject set %s validated: %d subjects, %d duplicated, %d unmatched, %d metadata issues%s",
                subject_set_id, len(listed), len(report["duplicated"]), len(report["unmatched"]), len(report["metadata_issues"]),
                f", {len(report.get('missing', []))} missing, {len(report.get('extra', []))} extra" if trapper else "",
            )
            yield report
            yield {"type": "done"}

        return events()
