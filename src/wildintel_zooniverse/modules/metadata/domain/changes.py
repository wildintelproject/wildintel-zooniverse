# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""What a subject's metadata should be, and how it differs."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import cast

from wildintel_zooniverse.modules.metadata.domain.records import Change
from wildintel_zooniverse.modules.trapper.domain.selection import TrapperSelection
from wildintel_zooniverse.modules.zooniverse.domain.subjects import trapper_metadata
from wildintel_zooniverse.shared.retry import RetryPolicy


def expected_metadata(trapper_url: str, media_id: int, file_name: str) -> dict[str, str]:
    zoo_name = f"{media_id}_x_{file_name}"
    return {**cast(dict[str, str], trapper_metadata(trapper_url, media_id, zoo_name)), "Filename": zoo_name}


def changes_for(current: Mapping[str, object], expected: Mapping[str, str]) -> list[Change]:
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
    """The Trapper images the metadata is rebuilt from."""
    url: str
    username: str
    password: str
    selection: TrapperSelection
