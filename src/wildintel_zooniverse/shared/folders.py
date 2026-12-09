# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Where the app keeps its files. Read these as attributes of the module (``folders.get_reports_dir()``), never import the
names, so they can be pointed elsewhere."""
from __future__ import annotations

from pathlib import Path

import platformdirs

APP_NAME = "wildintel-zooniverse"
DEFAULT_CONFIG_FILE = Path(platformdirs.user_config_dir(APP_NAME)) / "settings.toml"
# More settings files besides the default one: every .toml in CONFIGS_DIR. ACTIVE_CONFIG_POINTER names the one in use.
CONFIGS_DIR = DEFAULT_CONFIG_FILE.parent / "configs"
ACTIVE_CONFIG_POINTER = DEFAULT_CONFIG_FILE.parent / "active-config"


def get_app_documents_dir() -> Path:
    return Path(platformdirs.user_documents_dir()) / APP_NAME


def get_logs_dir() -> Path:
    """Next to settings.toml (see logging_setup)."""
    return DEFAULT_CONFIG_FILE.parent / "logs"


def get_sessions_dir() -> Path:
    """Where in-progress and interrupted wizard runs persist (modules.sessions)."""
    return get_app_documents_dir() / "sessions"


def get_reports_dir() -> Path:
    """Where the reports of the runs are kept (modules.reports)."""
    return get_app_documents_dir() / "reports"


def get_packages_dir() -> Path:
    """Where the Camtrap DP packages downloaded from an address are kept unpacked (modules.camtrapdp)."""
    return get_app_documents_dir() / "packages"
