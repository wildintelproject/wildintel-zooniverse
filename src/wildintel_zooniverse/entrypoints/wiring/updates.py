# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Puts the update check together (modules.updates)."""
from __future__ import annotations

import platform

from dishka import Provider, Scope, provide

from wildintel_zooniverse.modules.updates.application.use_cases import UpdateUseCases
from wildintel_zooniverse.modules.updates.domain.ports import UpdatesService
from wildintel_zooniverse.modules.updates.infrastructure.github_releases import GithubReleases
from wildintel_zooniverse.shared.version import current_version


class UpdatesProvider(Provider):
    scope = Scope.APP

    @provide
    def updates(self) -> UpdatesService:
        return UpdateUseCases(GithubReleases(), app_version=current_version, system=platform.system)
