# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The records of the settings."""
from __future__ import annotations

from dataclasses import dataclass, field

# The settings as plain data: each section's fields and values.
SettingsData = dict[str, dict[str, object]]


@dataclass(frozen=True)
class ConfigInfo:
    """One settings file the user can switch to."""
    id: str
    name: str
    path: str
    active: bool


# The settings themselves. What each value may be, and what the settings page says of it, is the file's schema's
# (infrastructure.schema), which is held to these fields and defaults.

@dataclass
class GeneralSettings:
    log_level: str = "INFO"
    # off, the app opens straight on the wizard
    show_welcome: bool = True
    # "normal" shows what most people need; "expert" shows every option too
    mode: str = "normal"


@dataclass
class TrapperSettings:
    base_url: str | None = None
    user_name: str | None = None
    user_password: str | None = None
    # the research project the wizard chooses by itself, by its pk
    default_research_project: int | None = None
    # how images are downloaded during an upload (wildintel-tools' own); retries back off from the delay
    download_workers: int = 4
    download_attempts: int = 5
    download_retry_delay: int = 15


@dataclass
class ZooniverseSettings:
    user_name: str | None = None
    user_password: str | None = None
    # the project the wizard chooses by itself, by its id
    default_project: int | None = None
    # the workflow it chooses, by its id: one of the default project's
    default_workflow: int | None = None
    upload_workers: int = 4
    upload_attempts: int = 5
    upload_retry_delay: int = 30
    # the export of classifications (wildintel-tools' ZOONIVERSE_CONNECTOR defaults)
    export_classified_by: str = "zooniverse@wildintel-project.org"
    export_max_file_size_mb: float = 1.5
    export_import_timeout: int = 600
    # blank: "exports" in the app's documents folder
    export_output_dir: str | None = None


@dataclass
class SequencesSettings:
    """The upload criteria a new run starts from; each run can change its own."""
    max_interval: int = 90
    images_per_sequence: int = 5
    only_classified: bool = False
    remove_middle_humans: bool = True
    remove_middle_vehicles: bool = False
    collapse_empty_sequences: bool = False


@dataclass
class Settings:
    GENERAL: GeneralSettings = field(default_factory=GeneralSettings)
    TRAPPER: TrapperSettings = field(default_factory=TrapperSettings)
    ZOONIVERSE: ZooniverseSettings = field(default_factory=ZooniverseSettings)
    SEQUENCES: SequencesSettings = field(default_factory=SequencesSettings)
