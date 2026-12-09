# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The real transfer: an image's file, over HTTP or from a package's folder, then its subject in Zooniverse."""
from __future__ import annotations

import logging
import shutil
import threading
from collections.abc import Mapping
from pathlib import Path
from urllib.parse import urlsplit

import httpx

from wildintel_zooniverse.modules.trapper.domain.sampling import Candidate
from wildintel_zooniverse.modules.upload.domain.ports import Transfer, Transfers
from wildintel_zooniverse.modules.zooniverse.domain.errors import ZooniverseRefused
from wildintel_zooniverse.modules.zooniverse.domain.ports import ZooniverseService
from wildintel_zooniverse.shared.http_errors import download_retryable
from wildintel_zooniverse.shared.logging_setup import debugging

logger = logging.getLogger(__name__)

# wildintel-tools' own: an expired session, fixed by logging in again.
_AUTH_KEYWORDS = ("logged in", "must be logged", "log in", "unauthorized", "unauthenticated")


class ZooniverseTransfer(Transfer):
    """Downloads the file from Trapper (public URL — no login needed, as in
    wildintel-tools), then creates its subject with the worker thread's own
    Zooniverse client."""

    def __init__(self, zooniverse: ZooniverseService, credentials: tuple[str, str], project_id: int, subject_set_id: int,
                 *, local_files: bool = False):
        self._local_files = local_files
        self._zooniverse = zooniverse
        self._credentials = credentials
        self._project_id = project_id
        self._subject_set_id = subject_set_id
        self._local = threading.local()
        self._http = httpx.Client(timeout=httpx.Timeout(60, connect=15), follow_redirects=True)

    def download(self, image: Candidate, path: Path) -> None:
        if not image.file_url:
            raise ValueError(f"Media {image.media_id} has no file URL to upload.")
        if urlsplit(image.file_url).scheme not in ("http", "https"):  # whatever its case, as modules.camtrapdp reads it
            # Never for Trapper's: a server could name any file of this computer.
            if not self._local_files:
                raise ValueError(f"Media {image.media_id} has no file URL to download.")
            shutil.copyfile(image.file_url, path)
            return
        with self._http.stream("GET", image.file_url) as response:
            response.raise_for_status()
            with path.open("wb") as f:
                for chunk in response.iter_bytes():
                    f.write(chunk)

    def download_retryable(self, exc: BaseException) -> bool:
        return download_retryable(exc)

    def upload(self, path: Path, metadata: Mapping[str, object]) -> str | None:
        client = getattr(self._local, "client", None)
        if client is None:
            client = self._local.client = self._zooniverse.new_client(*self._credentials)
        try:
            return self._zooniverse.create_subject(client, self._project_id, self._subject_set_id, path, metadata)
        except ZooniverseRefused as exc:
            if any(kw in str(exc).lower() for kw in _AUTH_KEYWORDS):
                logger.warning("Zooniverse session expired (%s) — logging in again before retrying.", exc, exc_info=debugging())
                self._local.client = None
            raise

    def close(self) -> None:
        self._http.close()


class ZooniverseTransfers(Transfers):
    def __init__(self, zooniverse: ZooniverseService) -> None:
        self._zooniverse = zooniverse

    def to_subject_set(self, credentials: tuple[str, str], project_id: int, subject_set_id: int, *, local_files: bool) -> Transfer:
        return ZooniverseTransfer(self._zooniverse, credentials, project_id, subject_set_id, local_files=local_files)
