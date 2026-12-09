# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""What a backup says of itself, and what restoring one did."""
from __future__ import annotations

from typing import TypedDict


class BackupManifest(TypedDict):
    format: str
    version: int
    app_version: str
    created_at: str
    counts: dict[str, int]


class BackupItem(TypedDict):
    kind: str
    id: str
    name: str
    here: bool


class BackupContents(TypedDict):
    manifest: BackupManifest
    items: list[BackupItem]


class Outcomes(TypedDict):
    added: int
    replaced: int
    kept: int


class RestoreResult(TypedDict):
    summary: dict[str, Outcomes]
