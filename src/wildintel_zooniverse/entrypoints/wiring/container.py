# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The container of the app: every module's provider (Dishka). The web app gives its services to the routers; the command
line asks the same container through the functions below."""
from __future__ import annotations

from functools import cache

from dishka import Container, make_container

from wildintel_zooniverse.entrypoints.wiring.camtrapdp import CamtrapProvider
from wildintel_zooniverse.modules.camtrapdp.domain.ports import CamtrapService
from wildintel_zooniverse.entrypoints.wiring.backup import BackupProvider
from wildintel_zooniverse.entrypoints.wiring.classifications import ClassificationsProvider
from wildintel_zooniverse.entrypoints.wiring.metadata import MetadataProvider
from wildintel_zooniverse.entrypoints.wiring.reports import ReportsProvider
from wildintel_zooniverse.entrypoints.wiring.sessions import SessionsProvider
from wildintel_zooniverse.entrypoints.wiring.settings import SettingsProvider
from wildintel_zooniverse.entrypoints.wiring.trapper import TrapperProvider
from wildintel_zooniverse.entrypoints.wiring.updates import UpdatesProvider
from wildintel_zooniverse.entrypoints.wiring.upload import UploadProvider
from wildintel_zooniverse.entrypoints.wiring.validation import ValidationProvider
from wildintel_zooniverse.entrypoints.wiring.zooniverse import ZooniverseProvider
from wildintel_zooniverse.modules.classifications.domain.ports import ClassificationsExportService
from wildintel_zooniverse.modules.metadata.domain.ports import MetadataService
from wildintel_zooniverse.modules.sessions.domain.ports import SessionsService
from wildintel_zooniverse.modules.settings.domain.ports import SettingsService
from wildintel_zooniverse.modules.trapper.domain.ports import TrapperService
from wildintel_zooniverse.modules.upload.domain.ports import UploadService
from wildintel_zooniverse.modules.validation.domain.ports import ValidationService
from wildintel_zooniverse.modules.zooniverse.domain.ports import SubjectDownloadsService, ZooniverseService
from wildintel_zooniverse.shared import logging_setup


def make_app_container() -> Container:
    return make_container(ReportsProvider(), BackupProvider(), SessionsProvider(), SettingsProvider(), ClassificationsProvider(),
                          TrapperProvider(), ZooniverseProvider(), CamtrapProvider(), UploadProvider(), ValidationProvider(),
                          MetadataProvider(), UpdatesProvider())


@cache
def app_container() -> Container:
    """The one container of the process, so every entry point works with the same services."""
    return make_app_container()


def connect_logging() -> None:
    """Tells the log which level the saved settings say: each entry point calls it before setting the log up."""
    logging_setup.use_saved_level(lambda: settings_service().load().GENERAL.log_level)


def settings_service() -> SettingsService:
    return app_container().get(SettingsService)


def sessions_service() -> SessionsService:
    return app_container().get(SessionsService)


def trapper_api() -> TrapperService:
    return app_container().get(TrapperService)


def zooniverse_api() -> ZooniverseService:
    return app_container().get(ZooniverseService)


def downloads_api() -> SubjectDownloadsService:
    return app_container().get(SubjectDownloadsService)


def upload_api() -> UploadService:
    return app_container().get(UploadService)


def validation_api() -> ValidationService:
    return app_container().get(ValidationService)


def metadata_api() -> MetadataService:
    return app_container().get(MetadataService)


def export_service() -> ClassificationsExportService:
    return app_container().get(ClassificationsExportService)


def camtrap_api() -> CamtrapService:
    return app_container().get(CamtrapService)
