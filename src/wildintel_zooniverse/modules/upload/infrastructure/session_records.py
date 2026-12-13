# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""A session's manifest, read as the domain's records: Pydantic checks the types, the records their own rules."""
from __future__ import annotations

from pydantic import TypeAdapter

from wildintel_zooniverse.modules.camtrapdp.domain.package import CamtrapSelection
from wildintel_zooniverse.modules.sessions.domain.records import Manifest
from wildintel_zooniverse.modules.trapper.domain.selection import TrapperSelection
from wildintel_zooniverse.shared.sampling import UploadCriteria
from wildintel_zooniverse.modules.upload.domain.destination import ZooniverseDestination
from wildintel_zooniverse.modules.upload.domain.ports import SessionRuns


class ManifestRecords(SessionRuns):
    def read(self, manifest: Manifest) -> tuple[TrapperSelection | CamtrapSelection, UploadCriteria, ZooniverseDestination]:
        selection: TrapperSelection | CamtrapSelection
        if manifest.get("source_type") == "camtrapdp":
            selection = TypeAdapter(CamtrapSelection).validate_python(manifest["selection"])
        else:
            selection = TypeAdapter(TrapperSelection).validate_python(manifest["selection"])
        return (
            selection,
            TypeAdapter(UploadCriteria).validate_python(manifest.get("criteria") or {}),
            TypeAdapter(ZooniverseDestination).validate_python(manifest.get("destination")),
        )
