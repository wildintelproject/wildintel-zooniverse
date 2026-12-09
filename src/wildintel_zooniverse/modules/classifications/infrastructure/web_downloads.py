# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Downloads with httpx, a line at a time."""
from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

import httpx

from wildintel_zooniverse.modules.classifications.domain.ports import Downloads
from wildintel_zooniverse.modules.zooniverse.domain import errors


class WebDownloads(Downloads):
    @contextmanager
    def lines(self, url: str) -> Iterator[tuple[int | None, Iterator[str]]]:
        # what is downloaded here is Zooniverse's export
        try:
            with httpx.stream("GET", url, timeout=httpx.Timeout(120, connect=15), follow_redirects=True) as response:
                response.raise_for_status()
                yield int(response.headers.get("content-length") or 0) or None, response.iter_lines()
        except httpx.ConnectError as exc:
            raise errors.ZooniverseUnreachable(str(exc)) from exc
        except httpx.TimeoutException as exc:
            raise errors.ZooniverseTimedOut(str(exc)) from exc
        except httpx.HTTPError as exc:
            raise errors.ZooniverseNetworkFailed(str(exc)) from exc
