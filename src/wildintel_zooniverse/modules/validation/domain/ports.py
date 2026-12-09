# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The contract of the validation (ValidationService)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Generator

from wildintel_zooniverse.modules.validation.domain.records import ValidationEvent
from wildintel_zooniverse.modules.validation.domain.report import TrapperComparison


class ValidationService(ABC):
    """All that the module of the validation offers."""

    @abstractmethod
    def validate_stream(
        self, zooniverse: tuple[str, str], subject_set_id: int, trapper: TrapperComparison | None = None,
    ) -> Generator[ValidationEvent, None, None]:
        """Validates a subject set, giving the events of the run:

        - {"type": "subjects", "total"}, then {"type": "progress", "phase": "subjects", "done"} as they are listed (not
          when the comparison reuses the subjects of the last validation).
        - With Trapper: {"type": "trapper", "total"}, then {"type": "deployment", ...} with each one's counts.
        - {"type": "report", ...}: the findings, then {"type": "done"}.

        The subject set, and Trapper's connection and collection, are checked right away (errors raise here)."""
