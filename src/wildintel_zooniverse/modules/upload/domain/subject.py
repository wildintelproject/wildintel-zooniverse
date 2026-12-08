"""The subject an uploaded Trapper image becomes: its name and metadata."""
from __future__ import annotations

from wildintel_zooniverse.modules.trapper.domain.sampling import Candidate

LICENSE = "http://creativecommons.org/licenses/by-nc/4.0/legalcode"


def zoo_filename(image: Candidate) -> str:
    """The media id leads, so an uploaded subject can be traced back to its
    Trapper media (see modules.zooniverse.domain.subjects, which only reads that
    leading id back — never the deployment id, which isn't in this name:
    Trapper's own file names already carry the deployment's location code)."""
    return f"{image.media_id}_x_{image.file_name}"


def subject_metadata(trapper_url: str, image: Candidate) -> dict:
    """wildintel-tools' own subject metadata (_build_metadata_from_trapper),
    as its update_subject_metadata leaves it: image_name — and "Filename",
    which create_subject copies from it — is the zoo_filename, not the
    original name, since that's how a subject is traced back to its Trapper
    media when its classifications are retrieved (the media id leads it).
    upload_collection itself still set the original name there, which
    update_subject_metadata was written to fix afterwards."""
    return trapper_metadata(trapper_url, image.media_id, zoo_filename(image))


def trapper_metadata(trapper_url: str, media_id: int, image_name: str) -> dict:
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
