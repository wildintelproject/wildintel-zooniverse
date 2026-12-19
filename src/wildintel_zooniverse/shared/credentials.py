# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The credentials a request may carry, which the requests of the modules that talk to Trapper or to Zooniverse are made of (#191)."""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel


class TrapperCredentials(BaseModel):
    # Any of these left blank falls back to settings.toml (see
    # TrapperService.resolve_credentials).
    url: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None


class ZooniverseCredentials(BaseModel):
    # Either left blank falls back to settings.toml (see
    # ZooniverseService.resolve_credentials).
    username: Optional[str] = None
    password: Optional[str] = None
