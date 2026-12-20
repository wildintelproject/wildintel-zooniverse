# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""
Server settings for the WildINTEL Zooniverse web backend (not to be confused
with the app's own settings.toml, modules.settings).

Priority order (highest to lowest):
  1. Environment variables                 WILDINTEL_ZOONIVERSE_WEB_PORT=9000 uvicorn main:app
  2. ~/.config/wildintel_zooniverse_web/.env
  3. <directory of this module>/.env (of the executable, in the packaged app)

Example .env
------------
WILDINTEL_ZOONIVERSE_WEB_PORT=8768
WILDINTEL_ZOONIVERSE_WEB_LOG_LEVEL=INFO
"""
import logging
import sys
from pathlib import Path

from platformdirs import user_config_dir
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _env_files() -> tuple[Path, ...]:
    """Ascending priority: later files win. The lowest is beside the executable of the packaged app (``__file__`` is inside the
    bundle there), else beside this module."""
    beside = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent
    return (
        beside / ".env",
        Path(user_config_dir("wildintel_zooniverse_web")) / ".env",
    )


class ServerSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_env_files(),
        env_prefix="WILDINTEL_ZOONIVERSE_WEB_",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
    )

    # One above wildintel-publisher's own defaults (8767/5174), so both
    # apps can run side by side.
    port: int = 8768
    log_level: str = "INFO"
    cors_origins: list[str] = [
        "http://localhost:5175",
        "http://localhost",
        "http://localhost:8768",
    ]
    # The names a request may say in its Host header (see web.access): this computer's, whatever the port.
    allowed_hosts: list[str] = ["127.0.0.1", "localhost", "[::1]"]

    @field_validator("log_level")
    @classmethod
    def _valid_log_level(cls, v: str) -> str:
        level = v.upper()
        if level not in ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"):
            raise ValueError(f"Invalid log level: {v!r}")
        return level


settings = ServerSettings()


def configure_logging() -> None:
    """Console + log file, at the settings page's level (see logging_setup).
    `log_level` here is only uvicorn's own, in development (wzcli)."""
    from wildintel_zooniverse.entrypoints.wiring.container import connect_logging
    from wildintel_zooniverse.shared import logging_setup

    connect_logging()
    logging_setup.configure()
