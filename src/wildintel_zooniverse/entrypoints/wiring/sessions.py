# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Puts the sessions together (modules.sessions)."""
from __future__ import annotations

from dishka import Provider, Scope, provide

from wildintel_zooniverse.modules.sessions.application.use_cases import SessionsUseCases
from wildintel_zooniverse.modules.sessions.domain.ports import SessionsService
from wildintel_zooniverse.modules.sessions.infrastructure.session_folders import SessionFolders
from wildintel_zooniverse.shared import folders


class SessionsProvider(Provider):
    scope = Scope.APP

    @provide
    def sessions(self) -> SessionsService:
        return SessionsUseCases(SessionFolders(lambda: folders.get_sessions_dir()))
