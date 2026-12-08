"""The settings and folders for the code not moved into modules yet (core/, cli/), which has no container to ask. No
module uses it."""
from __future__ import annotations

from pathlib import Path

from wildintel_zooniverse.entrypoints.wiring.settings import settings_service
from wildintel_zooniverse.modules.settings.domain.models import ConfigInfo  # noqa: F401
from wildintel_zooniverse.modules.settings.infrastructure.schema import Settings  # noqa: F401
from wildintel_zooniverse.shared import folders


def load_settings(config_file: Path | None = None) -> Settings:
    return settings_service().load(config_file)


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
