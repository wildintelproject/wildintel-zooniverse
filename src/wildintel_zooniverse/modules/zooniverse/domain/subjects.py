"""What the app knows of a Zooniverse subject: its image, its file name and which Trapper media it is.

A subject's media is read from its metadata in every way the app and wildintel-tools have recorded it: the
Filename/image_name prefix ("<media id>_x_…", as update-metadata reads it) or the external_id / origin
(…:media:<id>, as validation reads it)."""
from __future__ import annotations

import re
from pathlib import Path

from wildintel_zooniverse.modules.zooniverse.domain.records import SubjectSetInfo, TrapperMetadata
from wildintel_zooniverse.shared.documents import Document

# Zooniverse makes one classifications export per workflow every 24 hours.
EXPORT_COOLDOWN_S = 24 * 60 * 60
EXPORT_DONE_STATES = ("ready", "finished")

LICENSE = "http://creativecommons.org/licenses/by-nc/4.0/legalcode"

_NAME_RE = re.compile(r"^(\d+)_x_")
_EXTERNAL_ID_RE = re.compile(r":(\d+)$")
_MEDIA_ID_RE = re.compile(r":media:(\d+)\s*$")


def media_id_from_name(metadata: Document) -> int | None:
    """wildintel-tools' own (_get_trapper_resource_id_from_subjec)."""
    for key in ("Filename", "filename", "image_name"):
        value = metadata.get(key)
        if isinstance(value, str) and (match := _NAME_RE.match(value)):
            return int(match.group(1))
    value = metadata.get("external_id")
    if isinstance(value, str) and (match := _EXTERNAL_ID_RE.search(value.strip())):
        return int(match.group(1))
    return None


def media_id_from_origin(metadata: Document) -> int | None:
    """wildintel-tools' own (_media_id_from_subject_row): from origin, then external_id."""
    for key in ("origin", "external_id"):
        match = _MEDIA_ID_RE.search(str(metadata.get(key) or "").strip())
        if match:
            return int(match.group(1))
    return None


def media_id_of(metadata: Document) -> int | None:
    """The media by any of the ways it was recorded — older uploads only have the Filename's prefix."""
    return media_id_from_name(metadata) or media_id_from_origin(metadata)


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
