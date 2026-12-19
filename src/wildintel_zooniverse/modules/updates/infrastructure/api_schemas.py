# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""What the web API of the updates module receives and answers: the models of its routes (#191)."""
from __future__ import annotations

from typing import Optional

from wildintel_zooniverse.shared.answers import ExactAnswer


class HealthAnswer(ExactAnswer):
    status: str


class VersionAnswer(ExactAnswer):
    current: str


class UpdateCheckAnswer(ExactAnswer):
    current: str
    latest: Optional[str] = None
    update_available: bool
    release_url: Optional[str] = None
    download_url: Optional[str] = None
    error: Optional[str] = None
