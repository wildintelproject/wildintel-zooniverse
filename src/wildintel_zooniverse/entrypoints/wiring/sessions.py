"""Puts the sessions together (modules.sessions)."""
from __future__ import annotations

from functools import cache

from dishka import Provider, Scope, provide

from wildintel_zooniverse.modules.sessions.application.use_cases import SessionsUseCases
from wildintel_zooniverse.modules.sessions.domain.ports import SessionsService
from wildintel_zooniverse.modules.sessions.infrastructure.session_folders import SessionFolders
from wildintel_zooniverse.shared import folders


@cache
def sessions_service() -> SessionsService:
    """The sessions, for the code still in core/ and cli/, which has no container to ask."""
    return SessionsUseCases(SessionFolders(lambda: folders.get_sessions_dir()))


class SessionsProvider(Provider):
    scope = Scope.APP

    @provide
    def sessions(self) -> SessionsService:
        return sessions_service()
