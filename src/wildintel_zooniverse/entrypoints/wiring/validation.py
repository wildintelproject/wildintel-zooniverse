"""Puts the validation together (modules.validation)."""
from __future__ import annotations

from dishka import Provider, Scope, provide

from wildintel_zooniverse.modules.trapper.domain.ports import TrapperService
from wildintel_zooniverse.modules.zooniverse.domain.ports import ZooniverseService
from wildintel_zooniverse.modules.validation.application.use_cases import ValidationUseCases
from wildintel_zooniverse.modules.validation.domain.ports import ValidationService


class ValidationProvider(Provider):
    scope = Scope.APP

    @provide
    def validation(self, zooniverse: ZooniverseService, trapper: TrapperService) -> ValidationService:
        return ValidationUseCases(zooniverse, trapper)
