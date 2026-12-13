# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Images downloaded with httpx."""
from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import httpx

from wildintel_zooniverse.modules.zooniverse.domain.ports import ImageDownloads, ImageSession
from wildintel_zooniverse.shared.infrastructure.http_errors import download_retryable


class HttpImageSession(ImageSession):
    def __init__(self, client: httpx.Client) -> None:
        self._client = client

    def retryable(self, exc: BaseException) -> bool:
        return download_retryable(exc)

    def fetch(self, url: str, path: Path) -> None:
        with self._client.stream("GET", url) as response:
            response.raise_for_status()
            with path.open("wb") as f:
                for chunk in response.iter_bytes():
                    f.write(chunk)


class HttpImageDownloads(ImageDownloads):
    @contextmanager
    def session(self) -> Iterator[ImageSession]:
        with httpx.Client(timeout=httpx.Timeout(60, connect=15), follow_redirects=True) as client:
            yield HttpImageSession(client)
