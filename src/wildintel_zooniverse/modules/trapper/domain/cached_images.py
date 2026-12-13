# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""A candidate image as a session caches it, and back."""
from __future__ import annotations

from datetime import datetime

from wildintel_zooniverse.modules.trapper.domain.records import CachedImage
from wildintel_zooniverse.shared.sampling import Candidate


def to_data(c: Candidate) -> CachedImage:
    """A candidate as plain data, to keep it."""
    return {
        "media_id": c.media_id, "deployment_id": c.deployment_id, "timestamp": c.timestamp.isoformat(),
        "public": c.public, "observation_types": sorted(c.observation_types),
        "file_url": c.file_url, "file_name": c.file_name,
    }


def from_data(d: CachedImage) -> Candidate:
    return Candidate(
        media_id=d["media_id"], deployment_id=d["deployment_id"], timestamp=datetime.fromisoformat(d["timestamp"]),
        public=d["public"], observation_types=set(d["observation_types"]),
        file_url=d.get("file_url"), file_name=d.get("file_name"),
    )
