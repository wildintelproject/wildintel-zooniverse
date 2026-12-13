# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""What the update check reads of a release, and what it answers."""
from __future__ import annotations

from typing import TypedDict


class Asset(TypedDict, total=False):
    name: str
    browser_download_url: str


class Release(TypedDict, total=False):
    tag_name: str
    html_url: str
    draft: bool
    prerelease: bool
    assets: list[Asset]


class UpdateCheck(TypedDict):
    current: str
    latest: str | None
    update_available: bool
    release_url: str | None
    download_url: str | None
    error: str | None
