"""Puts Trapper together (modules.trapper)."""
from __future__ import annotations

from functools import cache

from dishka import Provider, Scope, provide

from wildintel_zooniverse.entrypoints.wiring.sessions import sessions_service
from wildintel_zooniverse.entrypoints.wiring.settings import settings_service
from wildintel_zooniverse.modules.trapper.application.use_cases import TrapperUseCases
from wildintel_zooniverse.modules.trapper.domain.ports import TrapperService
from wildintel_zooniverse.modules.trapper.infrastructure.import_files import CsvImportFiles
from wildintel_zooniverse.modules.trapper.infrastructure.sdk import SdkTrapperServer


@cache
def trapper_api() -> TrapperService:
    """Also for the code still in core/ and cli/, which has no container to ask."""
    return TrapperUseCases(SdkTrapperServer(), CsvImportFiles(), settings_service(), sessions_service())


class TrapperProvider(Provider):
    scope = Scope.APP

    @provide
    def trapper(self) -> TrapperService:
        return trapper_api()
