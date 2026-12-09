# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Which errors of a download over HTTP (httpx) may go away: for the adapters that download."""
from __future__ import annotations

import httpx


def download_retryable(exc: BaseException) -> bool:
    """Network failures and server-side errors — never a 4xx (a missing
    file stays missing)."""
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code >= 500 or exc.response.status_code == 429
    return isinstance(exc, httpx.TransportError)
