"""A session's manifest, read as the domain's records: Pydantic checks the types, the records their own rules."""
from __future__ import annotations

from pydantic import TypeAdapter

from wildintel_zooniverse.modules.trapper.domain.selection import TrapperSelection, UploadCriteria
from wildintel_zooniverse.modules.upload.domain.destination import ZooniverseDestination
from wildintel_zooniverse.modules.upload.domain.ports import SessionRuns


class ManifestRecords(SessionRuns):
    def read(self, manifest: dict) -> tuple[TrapperSelection, UploadCriteria, ZooniverseDestination]:
        return (
            TypeAdapter(TrapperSelection).validate_python(manifest["selection"]),
            TypeAdapter(UploadCriteria).validate_python(manifest.get("criteria") or {}),
            TypeAdapter(ZooniverseDestination).validate_python(manifest["destination"]),
        )
