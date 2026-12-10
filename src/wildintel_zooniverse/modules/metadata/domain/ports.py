# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The contract of the metadata (MetadataService)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Generator

from wildintel_zooniverse.modules.metadata.domain.records import MetadataEvent
from wildintel_zooniverse.modules.metadata.domain.changes import UpdateSettings
from wildintel_zooniverse.modules.trapper.domain.selection import TrapperSource
from wildintel_zooniverse.shared.id_lists import IdLists


class MetadataService(ABC):
    """All that the module of the metadata offers."""

    @abstractmethod
    def update_settings(self) -> UpdateSettings:
        """The saved ones."""

    @abstractmethod
    def update_stream(
        self, zooniverse: tuple[str, str], subject_set_id: int, trapper: TrapperSource, *, dry_run: bool,
        subjects: IdLists = IdLists(), settings: UpdateSettings | None = None,
    ) -> Generator[MetadataEvent, None, None]:
        """Updates, or as a dry run only reports, giving the events of the run:

        - {"type": "trapper", "total"}, then {"type": "deployment", "deployment_id", "media"} per deployment.
        - {"type": "subjects", "id", "name", "total"}.
        - {"type": "subject", "subject_id", "media_id", "status", "changes"} per subject: "filtered_out", "unchanged",
          "unmatched" (no media id), "not_found" (its media isn't in the selection), "would_update" (dry run),
          "updated" or "failed" (and why).
        - {"type": "done", ...}: how many of each.

        The subject set and Trapper's connection and collection are checked right away (errors raise here)."""
