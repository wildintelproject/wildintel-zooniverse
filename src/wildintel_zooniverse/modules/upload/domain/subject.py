# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The subject an uploaded image becomes: its name and metadata."""
from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import cast

from wildintel_zooniverse.shared.media import MediaId
from wildintel_zooniverse.modules.zooniverse.domain.records import TrapperMetadata
from wildintel_zooniverse.modules.trapper.domain.sampling import Candidate
from wildintel_zooniverse.modules.zooniverse.domain.subjects import trapper_metadata

def zoo_filename(image: Candidate) -> str:
    """The media id leads, so an uploaded subject can be traced back to its
    Trapper media (see modules.zooniverse.domain.subjects, which only reads that
    leading id back — never the deployment id, which isn't in this name:
    Trapper's own file names already carry the deployment's location code)."""
    return f"{image.media_id}_x_{image.file_name}"


def subject_metadata(trapper_url: str, image: Candidate) -> TrapperMetadata:
    """wildintel-tools' own subject metadata (_build_metadata_from_trapper),
    as its update_subject_metadata leaves it: image_name — and "Filename",
    which create_subject copies from it — is the zoo_filename, not the
    original name, since that's how a subject is traced back to its Trapper
    media when its classifications are retrieved (the media id leads it).
    upload_collection itself still set the original name there, which
    update_subject_metadata was written to fix afterwards."""
    return trapper_metadata(trapper_url, cast(int, image.media_id), zoo_filename(image))  # Trapper's are numbers


# ── from a Camtrap DP package ──
# Its ids are not Trapper's, even when they are numbers: neither the "<id>_x_" prefix nor external_id is used, which
# zooniverse's media_id_of would read as a Trapper media. "#" hides a field from the volunteers.

CAMTRAP_MEDIA_ID = "#mediaID"
_UNSAFE = re.compile(r"[^A-Za-z0-9._-]+")


def camtrap_filename(image: Candidate) -> str:
    name = _UNSAFE.sub("_", f"{image.media_id}__{image.file_name}").lstrip(".")
    return name[-200:]


def camtrap_metadata(image: Candidate, media_license: str | None) -> dict[str, str]:
    name = camtrap_filename(image)
    return {
        "image_name": name, "Filename": name, CAMTRAP_MEDIA_ID: str(image.media_id),
        "#deploymentID": image.deployment_id, **({"license": media_license} if media_license else {}),
    }


def camtrap_media_id_of(metadata: Mapping[str, object]) -> MediaId | None:
    value = metadata.get(CAMTRAP_MEDIA_ID)
    return value if isinstance(value, str) else None


@dataclass(frozen=True)
class Naming:
    """How a source's images become subjects, and how a subject says which of them it is."""
    filename: Callable[[Candidate], str]
    metadata: Callable[[Candidate], Mapping[str, object]]
    media_id_of: Callable[[Mapping[str, object]], MediaId | None]
