# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The images of a package as the sampling's candidates (modules.trapper.domain.sampling)."""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable

from wildintel_zooniverse.modules.camtrapdp.domain.package import Package, PackageMedia
from wildintel_zooniverse.modules.trapper.domain.sampling import Candidate


def is_image(media: PackageMedia) -> bool:
    return media.media_type.lower().startswith("image/")


def observation_types(package: Package, deployment_id: str) -> Callable[[PackageMedia], set[str]]:
    """What was observed in each image of the deployment: its own observations, and those of the events it falls in —
    leaving these out would let people through the filter of humans."""
    by_media: dict[str, set[str]] = defaultdict(set)
    events = []
    for o in package.observations:
        if o.deployment_id != deployment_id:
            continue
        if o.media_id:
            by_media[o.media_id].add(o.observation_type)
        elif o.start and o.end:
            events.append(o)

    def of(media: PackageMedia) -> set[str]:
        during = {o.observation_type for o in events if o.start and o.end and o.start <= media.timestamp <= o.end}
        return by_media.get(media.media_id, set()) | during

    return of


def candidates(
    package: Package, deployment_id: str, *, include_private: bool, locate: Callable[[str], str | None],
) -> list[Candidate]:
    """The deployment's images. `locate` says where an image's file is read from, None if it can't be."""
    types = observation_types(package, deployment_id)
    return [
        Candidate(
            media_id=m.media_id, deployment_id=deployment_id, timestamp=m.timestamp,
            public=m.file_public or include_private, observation_types=types(m),
            file_url=locate(m.file_path), file_name=m.file_name,
        )
        for m in package.media if m.deployment_id == deployment_id and is_image(m)
    ]
