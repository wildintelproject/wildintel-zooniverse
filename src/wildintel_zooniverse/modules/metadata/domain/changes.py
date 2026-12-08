"""What a subject's metadata should be, and how it differs."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from wildintel_zooniverse.modules.upload.domain.subject import trapper_metadata
from wildintel_zooniverse.shared.retry import RetryPolicy


def expected_metadata(trapper_url: str, media_id: int, file_name: str) -> dict:
    zoo_name = f"{media_id}_x_{file_name}"
    return {**trapper_metadata(trapper_url, media_id, zoo_name), "Filename": zoo_name}


def changes_for(current: dict, expected: dict) -> list[dict]:
    return [
        {"field": field, "old": current.get(field), "new": value}
        for field, value in expected.items() if current.get(field) != value
    ]


@dataclass(frozen=True)
class UpdateSettings:
    """How many subjects are saved at once, and how a save retries."""
    workers: int
    retry: RetryPolicy


@dataclass
class TrapperSource:
    """The Trapper images the metadata is rebuilt from: the run's selection."""
    url: str
    username: str
    password: str
    selection: Any
