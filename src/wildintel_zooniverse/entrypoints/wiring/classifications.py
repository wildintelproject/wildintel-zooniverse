"""Puts the export of the classifications together (modules.classifications).

Zooniverse is still core/, not a module: its side of the export is here until it is."""
from __future__ import annotations

from functools import cache

from dishka import Provider, Scope, provide

from wildintel_zooniverse.core.services import zooniverse_service
from wildintel_zooniverse.core.services.subject_media import media_id_of
from wildintel_zooniverse.entrypoints.wiring.settings import settings_service
from wildintel_zooniverse.entrypoints.wiring.trapper import trapper_api
from wildintel_zooniverse.modules.classifications.application.use_cases import ClassificationsExportUseCases
from wildintel_zooniverse.modules.classifications.domain.ports import (
    ClassificationsExportService, ZooniverseExports,
)
from wildintel_zooniverse.modules.classifications.infrastructure.export_folders import ExportFolders
from wildintel_zooniverse.modules.classifications.infrastructure.trapper_observations import TrapperObservationsOfTrapper
from wildintel_zooniverse.modules.classifications.infrastructure.web_downloads import WebDownloads
from wildintel_zooniverse.shared import folders


class _Zooniverse(ZooniverseExports):
    @property
    def cooldown_s(self) -> int:
        return zooniverse_service.EXPORT_COOLDOWN_S

    def workflow_name(self, credentials: tuple[str, str], workflow_id: int) -> str:
        return zooniverse_service.workflow_name(*credentials, workflow_id)

    def latest(self, credentials: tuple[str, str], workflow_id: int, *, strict: bool = False) -> dict | None:
        return zooniverse_service.classifications_export(*credentials, workflow_id, strict=strict)

    def generate(self, credentials: tuple[str, str], workflow_id: int) -> None:
        zooniverse_service.generate_classifications_export(*credentials, workflow_id)


@cache
def export_service() -> ClassificationsExportService:
    """Also for the command line, which has no container to ask."""
    return ClassificationsExportUseCases(
        _Zooniverse(), TrapperObservationsOfTrapper(trapper_api()), WebDownloads(), ExportFolders(), settings_service(),
        lambda: folders.get_app_documents_dir(), media_id_of,
    )


class ClassificationsProvider(Provider):
    scope = Scope.APP

    @provide
    def export(self) -> ClassificationsExportService:
        return export_service()
