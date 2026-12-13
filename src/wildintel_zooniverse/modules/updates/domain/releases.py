# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The rules of the releases: which is the newest, whether it is newer than this one, and which file to offer."""
from __future__ import annotations

from wildintel_zooniverse.modules.updates.domain.records import Release


def parse_version(version: str) -> tuple[int, ...]:
    """The numbers of a version (``v0.2.0``, ``0.2.0-rc1``): ``(0, 0, 0)`` when it has none."""
    try:
        return tuple(int(x) for x in version.lstrip("v").split("-")[0].split(".")[:3])
    except (ValueError, AttributeError):
        return (0, 0, 0)


def platform_keyword(system: str) -> str:
    """How the files of a release name an operating system (``platform.system()``'s answer)."""
    return {"Windows": "windows", "Darwin": "macos"}.get(system, "linux")


def download_url(release: Release, system: str) -> str | None:
    """The asset of the release built for this system (…-linux-x86_64.AppImage, …-windows-x64.exe, …-macos-arm64.dmg),
    else the release's own page."""
    keyword = platform_keyword(system)
    for asset in release.get("assets") or []:
        if keyword in asset.get("name", "").lower():
            return asset.get("browser_download_url")
    return release.get("html_url")


def latest_release(releases: list[Release]) -> Release | None:
    """The newest vX.Y.Z release — not the rolling "dev" pre-release, nor a draft."""
    candidates = [
        r for r in releases
        if r.get("tag_name", "").startswith("v") and not r.get("draft") and not r.get("prerelease")
    ]
    return max(candidates, key=lambda r: parse_version(r["tag_name"]), default=None)
