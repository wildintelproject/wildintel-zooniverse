# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The shape of settings.toml (domain.models.Settings), validated with Pydantic: each section, its fields, their descriptions and which are
secrets (``json_schema_extra={"secret": True}``)."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

LogLevel = Literal["ERROR", "WARNING", "INFO", "DEBUG"]
Mode = Literal["normal", "expert"]


class GeneralSettings(BaseModel):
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


class TrapperSettings(BaseModel):
    base_url: Optional[str] = Field(default=None, description="Trapper server URL. (TRAPPER.base_url)")
    user_name: Optional[str] = Field(default=None, description="Trapper username. (TRAPPER.user_name)")
    user_password: Optional[str] = Field(
        default=None, description="Trapper password. (TRAPPER.user_password)", json_schema_extra={"secret": True},
    )
    default_research_project: Optional[int] = Field(
        default=None, gt=0, description="The research project the wizard chooses by itself, by its pk. (TRAPPER.default_research_project)",
    )


    # How images are downloaded from Trapper during an upload — the defaults
    # are wildintel-tools' own. Retries back off exponentially from
    # download_retry_delay (see the RetryPolicy of the uploads).
    download_workers: int = Field(default=4, ge=1, le=32, description="Images downloaded at once. (TRAPPER.download_workers)")
    download_attempts: int = Field(default=5, ge=1, le=20, description="Attempts per download. (TRAPPER.download_attempts)")
    download_retry_delay: int = Field(
        default=15, ge=0, le=3600, description="Seconds before the first retry of a download. (TRAPPER.download_retry_delay)",
    )


class ZooniverseSettings(BaseModel):
    user_name: Optional[str] = Field(default=None, description="Zooniverse username. (ZOONIVERSE.user_name)")
    user_password: Optional[str] = Field(
        default=None, description="Zooniverse password. (ZOONIVERSE.user_password)", json_schema_extra={"secret": True},
    )
    default_project: Optional[int] = Field(
        default=None, gt=0, description="The project the wizard chooses by itself, by its id. (ZOONIVERSE.default_project)",
    )
    default_workflow: Optional[int] = Field(
        default=None, gt=0, description="The workflow of that project the forms choose by themselves, by its id. (ZOONIVERSE.default_workflow)",
    )
    # The same, for uploading them to Zooniverse.
    upload_workers: int = Field(default=4, ge=1, le=32, description="Images uploaded at once. (ZOONIVERSE.upload_workers)")
    upload_attempts: int = Field(default=5, ge=1, le=20, description="Attempts per upload. (ZOONIVERSE.upload_attempts)")
    upload_retry_delay: int = Field(
        default=30, ge=0, le=3600, description="Seconds before the first retry of an upload. (ZOONIVERSE.upload_retry_delay)",
    )
    # Exporting classifications to Trapper (see
    # the export of classifications) — wildintel-tools' own
    # ZOONIVERSE_CONNECTOR defaults.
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


class SequencesSettings(BaseModel):
    """The upload criteria a new wizard run starts from (see
    the UploadCriteria of Trapper's domain) — each run can
    still change its own. The defaults are wildintel-tools' own, except only_classified: off here."""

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


class Settings(BaseModel):
    GENERAL: GeneralSettings = Field(default_factory=GeneralSettings)
    TRAPPER: TrapperSettings = Field(default_factory=TrapperSettings)
    ZOONIVERSE: ZooniverseSettings = Field(default_factory=ZooniverseSettings)
    SEQUENCES: SequencesSettings = Field(default_factory=SequencesSettings)
