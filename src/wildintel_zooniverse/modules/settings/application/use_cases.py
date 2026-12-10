# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The use cases of the settings: the contract over the files."""
from __future__ import annotations

from collections.abc import Mapping
import builtins
from pathlib import Path

from wildintel_zooniverse.modules.settings.domain import rules
from wildintel_zooniverse.modules.settings.domain.models import ConfigInfo, Settings, SettingsData
from wildintel_zooniverse.modules.settings.domain.ports import SettingsFiles, SettingsService


class SettingsUseCases(SettingsService):
    def __init__(self, files: SettingsFiles) -> None:
        self._files = files

    def load(self, config_file: Path | None = None) -> Settings:
        return self._files.read(config_file or self.active_config_file())

    def load_saved(self, config_file: Path | None = None) -> Settings:
        return self._files.read(config_file or self.active_config_file(), environment=False)

    def save(self, settings: Settings, config_file: Path | None = None) -> None:
        self._files.write(config_file or self.active_config_file(), settings)

    def replace(self, settings: Settings) -> None:
        # The page shows what the environment's variables say; a field it sends back as it was shown is not the user's change.
        saved = self.load_saved()
        rules.keep_what_is_in_the_file(settings, self.load(), saved)
        rules.keep_what_is_saved(settings, saved, self.secret_fields())
        self.save(settings)

    def set_show_welcome(self, show: bool) -> None:
        settings = self.load_saved()
        settings.GENERAL.show_welcome = show
        self.save(settings)

    def set_default_research_project(self, pk: int | None) -> None:
        settings = self.load_saved()
        settings.TRAPPER.default_research_project = pk
        self.save(settings)

    def defaults(self) -> Settings:
        return self._files.defaults()

    def from_data(self, data: Mapping[str, object]) -> Settings:
        return self._files.from_data(data)

    def to_data(self, settings: Settings) -> SettingsData:
        return self._files.to_data(settings)

    def secret_fields(self) -> dict[str, builtins.list[str]]:
        return self._files.secret_fields()

    def _config_ids(self) -> builtins.list[str]:
        return [rules.DEFAULT_CONFIG_ID, *(i for i in self._files.extra_ids() if i != rules.DEFAULT_CONFIG_ID)]

    def active_config_id(self) -> str:
        chosen = self._files.chosen_id()
        return chosen if chosen in self._config_ids() else rules.DEFAULT_CONFIG_ID

    def active_config_file(self) -> Path:
        return self._files.path(self.active_config_id())

    def list_configs(self) -> builtins.list[ConfigInfo]:
        active = self.active_config_id()
        return [
            ConfigInfo(id=i, name=rules.DEFAULT_CONFIG_NAME if i == rules.DEFAULT_CONFIG_ID else i,
                       path=str(self._files.path(i)), active=i == active)
            for i in self._config_ids()
        ]

    def create_config(self, name: str) -> str:
        config_id = rules.new_config_id(name, self._config_ids())
        self._files.write(self._files.path(config_id), self._files.defaults())
        return config_id

    def set_active_config(self, config_id: str) -> None:
        self.config_file_for(config_id)
        self._files.choose(config_id)

    def config_file_for(self, config_id: str) -> Path:
        if config_id not in self._config_ids():
            raise rules.UnknownConfig(config_id)
        return self._files.path(config_id)

    def config_path(self, config_id: str) -> Path:
        rules.check_names_a_file(config_id)
        return self._files.path(config_id)
