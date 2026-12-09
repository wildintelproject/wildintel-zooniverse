# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Puts the settings together (modules.settings)."""
from __future__ import annotations

from dishka import Provider, Scope, provide

from wildintel_zooniverse.modules.settings.application.use_cases import SettingsUseCases
from wildintel_zooniverse.modules.settings.domain.ports import SettingsService
from wildintel_zooniverse.modules.settings.infrastructure.toml_files import TomlSettingsFiles
from wildintel_zooniverse.shared import folders


class SettingsProvider(Provider):
    scope = Scope.APP

    @provide
    def settings(self) -> SettingsService:
        return SettingsUseCases(TomlSettingsFiles(
            lambda: folders.DEFAULT_CONFIG_FILE, lambda: folders.CONFIGS_DIR, lambda: folders.ACTIVE_CONFIG_POINTER,
        ))
