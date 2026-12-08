"""What a run of the upload is."""
from __future__ import annotations

from dataclasses import dataclass

from wildintel_zooniverse.modules.upload.domain.destination import ZooniverseDestination
from wildintel_zooniverse.modules.trapper.domain.selection import TrapperSelection, UploadCriteria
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
    """What a session says to upload, and where."""
    task_id: str
    selection: TrapperSelection
    criteria: UploadCriteria
    destination: ZooniverseDestination
    # the run's whitelist/blacklist of Trapper media ids, applied after sampling
    media_lists: IdLists = IdLists()
