"""Puts the metadata together (modules.metadata)."""
from __future__ import annotations

from functools import cache

from dishka import Provider, Scope, provide

from wildintel_zooniverse.entrypoints.wiring.settings import settings_service
from wildintel_zooniverse.entrypoints.wiring.trapper import trapper_api
from wildintel_zooniverse.entrypoints.wiring.zooniverse import zooniverse_api
from wildintel_zooniverse.modules.metadata.application.use_cases import MetadataUseCases
from wildintel_zooniverse.modules.metadata.domain.ports import MetadataService


@cache
def metadata_api() -> MetadataService:
    """Also for the command line, which has no container to ask."""
    return MetadataUseCases(zooniverse_api(), trapper_api(), settings_service())


class MetadataProvider(Provider):
    scope = Scope.APP

    @provide
    def metadata(self) -> MetadataService:
        return metadata_api()
