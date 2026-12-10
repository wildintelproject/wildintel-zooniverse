# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The settings and folders, as short functions for the command line and the tests. No module uses it."""
from __future__ import annotations

from pathlib import Path

from wildintel_zooniverse.entrypoints.wiring.container import settings_service
from wildintel_zooniverse.modules.settings.domain.models import ConfigInfo, Settings  # noqa: F401
from wildintel_zooniverse.shared import folders


def load_settings(config_file: Path | None = None) -> Settings:
    return settings_service().load(config_file)


def load_saved_settings(config_file: Path | None = None) -> Settings:
    return settings_service().load_saved(config_file)


def save_settings(settings: Settings, config_file: Path | None = None) -> None:
    settings_service().save(settings, config_file)


def active_config_file() -> Path:
    return settings_service().active_config_file()


def list_configs() -> list[ConfigInfo]:
    return settings_service().list_configs()


def get_app_documents_dir() -> Path:
    return folders.get_app_documents_dir()


def get_sessions_dir() -> Path:
    return folders.get_sessions_dir()
