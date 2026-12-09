# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Puts Camtrap DP together (modules.camtrapdp)."""
from __future__ import annotations

from dishka import Provider, Scope, provide

from wildintel_zooniverse.modules.camtrapdp.application.use_cases import CamtrapUseCases
from wildintel_zooniverse.modules.camtrapdp.domain.ports import CamtrapService
from wildintel_zooniverse.modules.camtrapdp.infrastructure.packages import DiskPackages
from wildintel_zooniverse.shared import folders


class CamtrapProvider(Provider):
    scope = Scope.APP

    @provide
    def camtrap(self) -> CamtrapService:
        return CamtrapUseCases(DiskPackages(lambda: folders.get_packages_dir()))
