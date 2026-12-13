# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The releases of the app, as GitHub publishes them."""
from __future__ import annotations

import httpx

from wildintel_zooniverse.modules.updates.domain.ports import ReleaseSource, ReleasesUnavailable
from wildintel_zooniverse.modules.updates.domain.records import Release

GITHUB_RELEASES = "https://api.github.com/repos/wildintelproject/wildintel-zooniverse/releases"


class GithubReleases(ReleaseSource):
    """GitHub's API of releases."""

    def __init__(self, client: httpx.Client | None = None, *, url: str = GITHUB_RELEASES) -> None:
        """Builds the adapter.

        Args:
            client: The HTTP client; by default one that gives up after 5 seconds.
            url: Where the list of releases is.
        """
        self._client, self._url = client or httpx.Client(timeout=5.0), url

    def list_releases(self) -> list[Release]:
        """See ``ReleaseSource.list_releases``."""
        try:
            response = self._client.get(self._url, params={"per_page": 30}, headers={"Accept": "application/vnd.github+json"})
            response.raise_for_status()
            releases: list[Release] = response.json()
        except (httpx.HTTPError, ValueError) as exc:  # offline, a rate limit (HTTPError), a body that is not JSON (ValueError)
            raise ReleasesUnavailable(str(exc)) from exc
        return releases
