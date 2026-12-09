# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Zooniverse's classifications exports, through the contract of Zooniverse."""
from __future__ import annotations

from wildintel_zooniverse.modules.zooniverse.domain.records import ClassificationsExport
from wildintel_zooniverse.modules.classifications.domain.ports import ZooniverseExports
from wildintel_zooniverse.modules.zooniverse.domain.ports import ZooniverseService
from wildintel_zooniverse.modules.zooniverse.domain.subjects import EXPORT_COOLDOWN_S


class ZooniverseExportsOfZooniverse(ZooniverseExports):
    cooldown_s = EXPORT_COOLDOWN_S

    def __init__(self, zooniverse: ZooniverseService) -> None:
        self._zooniverse = zooniverse

    def workflow_name(self, credentials: tuple[str, str], workflow_id: int) -> str:
        return self._zooniverse.workflow_name(*credentials, workflow_id)

    def latest(self, credentials: tuple[str, str], workflow_id: int, *, strict: bool = False) -> ClassificationsExport | None:
        return self._zooniverse.classifications_export(*credentials, workflow_id, strict=strict)

    def generate(self, credentials: tuple[str, str], workflow_id: int) -> None:
        self._zooniverse.generate_classifications_export(*credentials, workflow_id)
