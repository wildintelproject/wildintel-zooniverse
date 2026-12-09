# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""What the app knows of a Zooniverse subject: its image, its file name and which Trapper media it is.

A subject's media is read from its metadata in every way the app and wildintel-tools have recorded it
(see media_id_of)."""
from __future__ import annotations

import re
from collections.abc import Mapping
from pathlib import Path

from wildintel_zooniverse.modules.zooniverse.domain.records import SubjectSetInfo, TrapperMetadata
from wildintel_zooniverse.shared.documents import Document

# Zooniverse makes one classifications export per workflow every 24 hours.
EXPORT_COOLDOWN_S = 24 * 60 * 60
EXPORT_DONE_STATES = ("ready", "finished")

LICENSE = "http://creativecommons.org/licenses/by-nc/4.0/legalcode"

# Where a subject's metadata says its Trapper media, the first that does wins: the "<media id>_x_…" prefix of
# its file name (older uploads have only this), external_id ("…:<media id>") and origin ("…:media:<media id>").
_NAME_PREFIX = re.compile(r"^(\d+)_x_")
_MEDIA_ID_PLACES = (
    ("Filename", _NAME_PREFIX),
    ("filename", _NAME_PREFIX),
    ("image_name", _NAME_PREFIX),
    ("external_id", re.compile(r":(\d+)$")),
    ("origin", re.compile(r":media:(\d+)$")),
)


def media_id_of(metadata: Mapping[str, object]) -> int | None:
    """The Trapper media a subject is of, or None. The one way to match them, for every module."""
    for key, pattern in _MEDIA_ID_PLACES:
        value = metadata.get(key)
        if isinstance(value, str) and (match := pattern.search(value.rstrip())):
            return int(match.group(1))
    return None


def image_url(locations: list | None) -> str | None:
    for location in locations or []:
        for mime, url in location.items():
            if mime.startswith("image/"):
                return url
    return None


# wildintel-tools' own (SubjectsComponent.download): where a subject's
# original file name may be.
_NAME_KEYS = ("Filename", "filename", "file_name", "name", "display_name")


def subject_file_name(subject_id, metadata: Document, url: str | None) -> str:
    """wildintel-tools' own download name: "{subject id}_{original name}" —
    the original name from the metadata, or the URL's last part."""
    original = next((str(metadata[k]) for k in _NAME_KEYS if metadata.get(k)), None)
    if original is None:
        original = (url or "").rstrip("/").rsplit("/", 1)[-1] or "image"
    return f"{subject_id}_{Path(original).name}"


def folder_name(subject_set: SubjectSetInfo) -> str:
    safe = re.sub(r"[^\w.-]+", "_", subject_set["display_name"] or "").strip("_")
    return f"{subject_set['id']}_{safe}" if safe else str(subject_set["id"])


def trapper_metadata(trapper_url: str, media_id: int, image_name: str) -> TrapperMetadata:
    """A subject's metadata for a Trapper media — also what validation
    expects to find."""
    base = trapper_url.rstrip("/") + "/"
    media = f"{base}storage/resource/media/{media_id}"
    return {
        "external_id": f"{base}:media:{media_id}",
        "preview": f"{media}/pfile/",
        "link": f"{media}/file/",
        "thumbnail": f"{media}/tfile/",
        "origin": base,
        "license": LICENSE,
        "image_name": image_name,
    }
