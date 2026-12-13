# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The use cases of the update check."""
from __future__ import annotations

import logging
from collections.abc import Callable

from wildintel_zooniverse.modules.updates.domain import releases as rules
from wildintel_zooniverse.modules.updates.domain.ports import ReleaseSource, ReleasesUnavailable, UpdatesService
from wildintel_zooniverse.modules.updates.domain.records import UpdateCheck

logger = logging.getLogger(__name__)


class UpdateUseCases(UpdatesService):
    """The contract of the update check over where the releases are published."""

    def __init__(self, source: ReleaseSource, *, app_version: Callable[[], str], system: Callable[[], str]) -> None:
        """Builds the use cases.

        Args:
            source: Where the releases are published.
            app_version: Gives the version of the app.
            system: Gives the name of this operating system (``platform.system()``).
        """
        self._source, self._app_version, self._system = source, app_version, system

    def check(self) -> UpdateCheck:
        """See ``UpdatesService.check``."""
        current = self._app_version()
        result = UpdateCheck(
            current=current, latest=None, update_available=False, release_url=None, download_url=None, error=None,
        )
        if current == "dev":
            return result
        try:
            release = rules.latest_release(self._source.list_releases())
        except ReleasesUnavailable as exc:
            logger.warning("Could not check for updates: %s", exc)
            return {**result, "error": f"Could not check for updates: {exc}"}
        if release is None:
            return result
        latest = release["tag_name"].removeprefix("v")
        return {
            **result, "latest": latest, "update_available": rules.parse_version(latest) > rules.parse_version(current),
            "release_url": release.get("html_url"), "download_url": rules.download_url(release, self._system()),
        }
