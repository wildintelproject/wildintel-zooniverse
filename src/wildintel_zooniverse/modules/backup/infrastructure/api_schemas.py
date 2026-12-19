# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""What the web API of the backup module receives and answers: the models of its routes (#191)."""
from __future__ import annotations

from typing import Literal, Optional

from wildintel_zooniverse.shared.answers import Answer


class BackupManifestAnswer(Answer):
    format: str
    version: int
    app_version: Optional[str] = None
    created_at: Optional[str] = None
    counts: Optional[dict[str, int]] = None


class BackupItemAnswer(Answer):
    kind: Literal["configs", "reports"]
    id: str
    name: str
    here: bool


class BackupContentsAnswer(Answer):
    manifest: BackupManifestAnswer
    items: list[BackupItemAnswer]


class OutcomesAnswer(Answer):
    added: int
    replaced: int
    kept: int


class RestoreSummaryAnswer(Answer):
    """What putting a backup back did to each kind of thing it holds (``rules.KINDS``): the summary always has both."""

    configs: OutcomesAnswer
    reports: OutcomesAnswer


class RestoreAnswer(Answer):
    summary: RestoreSummaryAnswer
