# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""What the web API of the backup module receives and answers: the models of its routes (#191)."""
from __future__ import annotations

from typing import Optional

from wildintel_zooniverse.shared.answers import Answer


class BackupManifestAnswer(Answer):
    format: str
    version: int
    app_version: Optional[str] = None
    created_at: Optional[str] = None
    counts: Optional[dict[str, int]] = None


class BackupItemAnswer(Answer):
    kind: str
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


class RestoreAnswer(Answer):
    summary: dict[str, OutcomesAnswer]
