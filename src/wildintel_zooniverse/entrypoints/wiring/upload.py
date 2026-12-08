"""Puts the upload together (modules.upload).

A session's records are read with the API's schemas, which are still in core/."""
from __future__ import annotations

from functools import cache
from typing import Any

from dishka import Provider, Scope, provide

from wildintel_zooniverse.core.schemas.requests import TrapperSelection, UploadCriteria, ZooniverseDestination
from wildintel_zooniverse.entrypoints.wiring.sessions import sessions_service
from wildintel_zooniverse.entrypoints.wiring.settings import settings_service
from wildintel_zooniverse.entrypoints.wiring.trapper import trapper_api
from wildintel_zooniverse.entrypoints.wiring.zooniverse import zooniverse_api
from wildintel_zooniverse.modules.upload.application.use_cases import UploadUseCases
from wildintel_zooniverse.modules.upload.domain.ports import SessionRuns, UploadService
from wildintel_zooniverse.modules.upload.infrastructure.zooniverse_transfer import ZooniverseTransfers


class _SessionRuns(SessionRuns):
    def read(self, manifest: dict) -> tuple[Any, Any, Any]:
        return (
            TrapperSelection.model_validate(manifest["selection"]),
            UploadCriteria.model_validate(manifest.get("criteria") or {}),
            ZooniverseDestination.model_validate(manifest["destination"]),
        )


@cache
def upload_api() -> UploadService:
    """Also for the command line, which has no container to ask."""
    return UploadUseCases(trapper_api(), zooniverse_api(), sessions_service(), settings_service(),
                          ZooniverseTransfers(zooniverse_api()), _SessionRuns())


class UploadProvider(Provider):
    scope = Scope.APP

    @provide
    def upload(self) -> UploadService:
        return upload_api()
