"""The container of the app: every module's provider (Dishka)."""
from __future__ import annotations

from dishka import Container, make_container

from wildintel_zooniverse.entrypoints.wiring.backup import BackupProvider
from wildintel_zooniverse.entrypoints.wiring.classifications import ClassificationsProvider
from wildintel_zooniverse.entrypoints.wiring.metadata import MetadataProvider
from wildintel_zooniverse.entrypoints.wiring.reports import ReportsProvider
from wildintel_zooniverse.entrypoints.wiring.sessions import SessionsProvider
from wildintel_zooniverse.entrypoints.wiring.settings import SettingsProvider
from wildintel_zooniverse.entrypoints.wiring.trapper import TrapperProvider
from wildintel_zooniverse.entrypoints.wiring.upload import UploadProvider
from wildintel_zooniverse.entrypoints.wiring.validation import ValidationProvider
from wildintel_zooniverse.entrypoints.wiring.zooniverse import ZooniverseProvider


def make_app_container() -> Container:
    return make_container(ReportsProvider(), BackupProvider(), SessionsProvider(), SettingsProvider(), ClassificationsProvider(), TrapperProvider(), ZooniverseProvider(), UploadProvider(), ValidationProvider(), MetadataProvider())
