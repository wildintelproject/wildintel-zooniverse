"""Downloads with httpx, a line at a time."""
from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

import httpx

from wildintel_zooniverse.modules.classifications.domain.ports import Downloads


class WebDownloads(Downloads):
    @contextmanager
    def lines(self, url: str) -> Iterator[tuple[int | None, Iterator[str]]]:
        with httpx.stream("GET", url, timeout=httpx.Timeout(120, connect=15), follow_redirects=True) as response:
            response.raise_for_status()
            yield int(response.headers.get("content-length") or 0) or None, response.iter_lines()
