"""The container of the app: every module's provider (Dishka)."""
from __future__ import annotations

from dishka import Container, make_container

from wildintel_zooniverse.entrypoints.wiring.backup import BackupProvider
from wildintel_zooniverse.entrypoints.wiring.reports import ReportsProvider


def make_app_container() -> Container:
    return make_container(ReportsProvider(), BackupProvider())
