# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The contract of the settings (SettingsService) and its port: the files they are kept in.

The settings themselves are domain.models.Settings; the adapter validates what it reads (infrastructure.schema)."""
from __future__ import annotations

from collections.abc import Mapping
import builtins
from abc import ABC, abstractmethod
from pathlib import Path

from wildintel_zooniverse.modules.settings.domain.models import ConfigInfo, Settings, SettingsData


class SettingsService(ABC):
    """All that the module of the settings offers."""

    @abstractmethod
    def load(self, config_file: Path | None = None) -> Settings:
        """The settings of a file, the active config's by default. A file that isn't there is written with the defaults."""

    @abstractmethod
    def load_saved(self, config_file: Path | None = None) -> Settings:
        """What a file holds, without the environment's WILDINTEL_ZOONIVERSE_* variables: what is to be changed and saved
        again starts from this — `load` would write those variables into the file."""

    @abstractmethod
    def save(self, settings: Settings, config_file: Path | None = None) -> None:
        """Writes them, into the active config by default."""

    @abstractmethod
    def replace(self, settings: Settings) -> None:
        """Saves what the settings page sends: its blank secrets are filled with the saved ones, in place. What the page
        shows of an environment variable is not saved, unless it was changed there."""

    @abstractmethod
    def set_show_welcome(self, show: bool) -> None:
        """Saves only whether the welcome page is shown."""

    @abstractmethod
    def set_default_research_project(self, pk: int | None) -> None:
        """Saves only the Trapper research project the wizard chooses by itself (None: none)."""

    @abstractmethod
    def defaults(self) -> Settings:
        """A record with every default."""

    @abstractmethod
    def from_data(self, data: Mapping[str, object]) -> Settings:
        """The record of that data, validated. Raises ValueError."""

    @abstractmethod
    def to_data(self, settings: Settings) -> SettingsData:
        """The record as plain data."""

    @abstractmethod
    def secret_fields(self) -> dict[str, builtins.list[str]]:
        """The names of the secrets, by section, for each section that has any."""

    @abstractmethod
    def active_config_id(self) -> str:
        """The config in use: the chosen one, or the default one if none was or it is gone."""

    @abstractmethod
    def active_config_file(self) -> Path:
        """Its file, written or not."""

    @abstractmethod
    def list_configs(self) -> builtins.list[ConfigInfo]:
        """Every config, the default one first, the one in use flagged."""

    @abstractmethod
    def create_config(self, name: str) -> str:
        """Writes a new config with the defaults, without activating it, and gives its id. Raises BadConfigName."""

    @abstractmethod
    def set_active_config(self, config_id: str) -> None:
        """Raises UnknownConfig."""

    @abstractmethod
    def config_file_for(self, config_id: str) -> Path:
        """The file of an existing config. Raises UnknownConfig."""

    @abstractmethod
    def config_path(self, config_id: str) -> Path:
        """Where a config of that id is, or would be. Raises BadConfigName."""


class SettingsFiles(ABC):
    """Where the settings are kept."""

    @abstractmethod
    def path(self, config_id: str) -> Path:
        """The file of a config, written or not."""

    @abstractmethod
    def extra_ids(self) -> list[str]:
        """The configs besides the default one, sorted."""

    @abstractmethod
    def chosen_id(self) -> str | None:
        """The config chosen, which may be gone since."""

    @abstractmethod
    def choose(self, config_id: str) -> None:
        """Keeps which config is in use."""

    @abstractmethod
    def read(self, path: Path, *, environment: bool = True) -> Settings:
        """The settings of a file, validated; written with the defaults first if it isn't there. With `environment`
        (the default) the environment's variables override what the file says; without it, it is the file alone."""

    @abstractmethod
    def write(self, path: Path, settings: Settings) -> None:
        """Writes them."""

    @abstractmethod
    def defaults(self) -> Settings:
        """A record with every default."""

    @abstractmethod
    def from_data(self, data: Mapping[str, object]) -> Settings:
        """The record of that data, validated. Raises ValueError."""

    @abstractmethod
    def to_data(self, settings: Settings) -> SettingsData:
        """The record as plain data."""

    @abstractmethod
    def secret_fields(self) -> dict[str, list[str]]:
        """The names of the secrets, by section."""
