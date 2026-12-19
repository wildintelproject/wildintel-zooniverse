# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""What the web API of the settings module receives and answers: the models of its routes (#191)."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

from wildintel_zooniverse.shared.answers import ExactAnswer


LogLevel = Literal["ERROR", "WARNING", "INFO", "DEBUG"]


Mode = Literal["normal", "expert"]


class GeneralSettingsBody(BaseModel):
    log_level: LogLevel = Field(
        default="INFO",
        description="How much the app logs, to the console and its log file. (GENERAL.log_level)",
    )
    show_welcome: bool = Field(
        default=True,
        description="Whether the welcome page is shown when the app opens: off, it opens straight on the wizard. (GENERAL.show_welcome)",
    )
    mode: Mode = Field(
        default="normal",
        description="Normal shows what most people need; expert shows every option too. (GENERAL.mode)",
    )


class TrapperSettingsBody(BaseModel):
    base_url: Optional[str] = Field(default=None, description="Trapper server URL. (TRAPPER.base_url)")
    user_name: Optional[str] = Field(default=None, description="Trapper username. (TRAPPER.user_name)")
    user_password: Optional[str] = Field(
        default=None, description="Trapper password. (TRAPPER.user_password)"
    )
    default_research_project: Optional[int] = Field(
        default=None, gt=0, description="The research project the wizard chooses by itself, by its pk. (TRAPPER.default_research_project)",
    )
    download_workers: int = Field(default=4, ge=1, le=32, description="Images downloaded at once. (TRAPPER.download_workers)")
    download_attempts: int = Field(default=5, ge=1, le=20, description="Attempts per download. (TRAPPER.download_attempts)")
    download_retry_delay: int = Field(
        default=15, ge=0, le=3600, description="Seconds before the first retry of a download. (TRAPPER.download_retry_delay)",
    )


class ZooniverseSettingsBody(BaseModel):
    user_name: Optional[str] = Field(default=None, description="Zooniverse username. (ZOONIVERSE.user_name)")
    user_password: Optional[str] = Field(
        default=None, description="Zooniverse password. (ZOONIVERSE.user_password)"
    )
    default_project: Optional[int] = Field(
        default=None, gt=0, description="The project the wizard chooses by itself, by its id. (ZOONIVERSE.default_project)",
    )
    default_workflow: Optional[int] = Field(
        default=None, gt=0, description="The workflow of that project the forms choose by themselves, by its id. (ZOONIVERSE.default_workflow)",
    )
    upload_workers: int = Field(default=4, ge=1, le=32, description="Images uploaded at once. (ZOONIVERSE.upload_workers)")
    upload_attempts: int = Field(default=5, ge=1, le=20, description="Attempts per upload. (ZOONIVERSE.upload_attempts)")
    upload_retry_delay: int = Field(
        default=30, ge=0, le=3600, description="Seconds before the first retry of an upload. (ZOONIVERSE.upload_retry_delay)",
    )
    export_classified_by: str = Field(
        default="zooniverse@wildintel-project.org",
        description="Who the exported observations are classified by. (ZOONIVERSE.export_classified_by)",
    )
    export_max_file_size_mb: float = Field(
        default=1.5, gt=0, le=1000,
        description="Largest CSV to import into Trapper, in MB — bigger exports are split. (ZOONIVERSE.export_max_file_size_mb)",
    )
    export_import_timeout: int = Field(
        default=600, ge=30, le=7200,
        description="Seconds to wait for Trapper to import each CSV — it imports it before answering, which takes minutes for a big one. (ZOONIVERSE.export_import_timeout)",
    )
    export_output_dir: Optional[str] = Field(
        default=None,
        description="Folder the exported CSVs are written to — blank: \"exports\" in the app's documents folder. (ZOONIVERSE.export_output_dir)",
    )


class SequencesSettingsBody(BaseModel):
    max_interval: int = Field(default=90, ge=1, description="Max. seconds between images of a sequence. (SEQUENCES.max_interval)")
    images_per_sequence: int = Field(default=5, ge=1, description="Images kept from each sequence. (SEQUENCES.images_per_sequence)")
    only_classified: bool = Field(default=False, description="Only images with a real observation. (SEQUENCES.only_classified)")
    remove_middle_humans: bool = Field(default=True, description="Remove humans from middle sequences. (SEQUENCES.remove_middle_humans)")
    remove_middle_vehicles: bool = Field(
        default=False, description="Remove vehicles from middle sequences. (SEQUENCES.remove_middle_vehicles)",
    )
    collapse_empty_sequences: bool = Field(
        default=False,
        description="Reduce sequences with only 'empty' images to their second image. (SEQUENCES.collapse_empty_sequences)",
    )


class SettingsBody(BaseModel):
    """Every setting, as the settings page sends them. The same fields and limits as the file's schema, which a test holds."""

    GENERAL: GeneralSettingsBody = Field(default_factory=GeneralSettingsBody)
    TRAPPER: TrapperSettingsBody = Field(default_factory=TrapperSettingsBody)
    ZOONIVERSE: ZooniverseSettingsBody = Field(default_factory=ZooniverseSettingsBody)
    SEQUENCES: SequencesSettingsBody = Field(default_factory=SequencesSettingsBody)


class OkAnswer(ExactAnswer):
    ok: bool


class GeneralSettingsAnswer(ExactAnswer):
    mode: Mode
    log_level: LogLevel
    show_welcome: bool
    # read-only: where the log goes, and the level the environment sets instead, if any
    log_file: str
    log_level_override: Optional[LogLevel] = None


class TrapperSettingsAnswer(ExactAnswer):
    """The Trapper settings: never the password, only whether one is saved."""

    base_url: Optional[str] = None
    user_name: Optional[str] = None
    has_password: bool
    default_research_project: Optional[int] = None
    download_workers: int
    download_attempts: int
    download_retry_delay: int


class ZooniverseSettingsAnswer(ExactAnswer):
    """The Zooniverse settings: never the password, only whether one is saved."""

    user_name: Optional[str] = None
    has_password: bool
    default_project: Optional[int] = None
    default_workflow: Optional[int] = None
    upload_workers: int
    upload_attempts: int
    upload_retry_delay: int
    export_classified_by: str
    export_max_file_size_mb: float
    export_import_timeout: int
    export_output_dir: Optional[str] = None


class SequencesSettingsAnswer(ExactAnswer):
    max_interval: int
    images_per_sequence: int
    only_classified: bool
    remove_middle_humans: bool
    remove_middle_vehicles: bool
    collapse_empty_sequences: bool


class SettingsAnswer(ExactAnswer):
    """Every setting, as the settings page shows them (``SettingsBody`` is what it sends back)."""

    GENERAL: GeneralSettingsAnswer
    TRAPPER: TrapperSettingsAnswer
    ZOONIVERSE: ZooniverseSettingsAnswer
    SEQUENCES: SequencesSettingsAnswer


class ShowWelcomeAnswer(ExactAnswer):
    show_welcome: bool


class DefaultResearchProjectAnswer(ExactAnswer):
    default_research_project: Optional[int] = None


class BrowseFolderAnswer(ExactAnswer):
    """The folder that was picked, or none when the picker was cancelled."""

    path: Optional[str] = None


class ConfigInfoAnswer(ExactAnswer):
    """One settings file the app can run on."""

    id: str
    name: str
    path: str
    active: bool
