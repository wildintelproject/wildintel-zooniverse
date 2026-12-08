"""Puts the settings together (modules.settings), and tells the log which level they say."""
from __future__ import annotations

from functools import cache

from dishka import Provider, Scope, provide

from wildintel_zooniverse.modules.settings.application.use_cases import SettingsUseCases
from wildintel_zooniverse.modules.settings.domain.ports import SettingsService
from wildintel_zooniverse.modules.settings.infrastructure.toml_files import TomlSettingsFiles
from wildintel_zooniverse.shared import folders, logging_setup


@cache
def settings_service() -> SettingsService:
    return SettingsUseCases(TomlSettingsFiles(
        lambda: folders.DEFAULT_CONFIG_FILE, lambda: folders.CONFIGS_DIR, lambda: folders.ACTIVE_CONFIG_POINTER,
    ))


logging_setup.use_saved_level(lambda: settings_service().load().GENERAL.log_level)


class SettingsProvider(Provider):
    scope = Scope.APP

    @provide
    def settings(self) -> SettingsService:
        return settings_service()
