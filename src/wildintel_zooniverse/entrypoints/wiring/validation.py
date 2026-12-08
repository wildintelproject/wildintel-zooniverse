"""Puts the validation together (modules.validation)."""
from __future__ import annotations

from functools import cache

from dishka import Provider, Scope, provide

from wildintel_zooniverse.entrypoints.wiring.trapper import trapper_api
from wildintel_zooniverse.entrypoints.wiring.zooniverse import zooniverse_api
from wildintel_zooniverse.modules.validation.application.use_cases import ValidationUseCases
from wildintel_zooniverse.modules.validation.domain.ports import ValidationService


@cache
def validation_api() -> ValidationService:
    """Also for the command line, which has no container to ask."""
    return ValidationUseCases(zooniverse_api(), trapper_api())


class ValidationProvider(Provider):
    scope = Scope.APP

    @provide
    def validation(self) -> ValidationService:
        return validation_api()
