"""What a run of the upload is."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from wildintel_zooniverse.shared.id_lists import IdLists
from wildintel_zooniverse.shared.retry import RetryPolicy


@dataclass(frozen=True)
class TransferSettings:
    """How many threads each step has, and how it retries — the settings page's."""
    download_workers: int
    download_retry: RetryPolicy
    upload_workers: int
    upload_retry: RetryPolicy


@dataclass
class UploadRun:
    """What a session says to upload, and where: the API's selection, criteria and destination."""
    task_id: str
    selection: Any
    criteria: Any
    destination: Any
    # the run's whitelist/blacklist of Trapper media ids, applied after sampling
    media_lists: IdLists = IdLists()
