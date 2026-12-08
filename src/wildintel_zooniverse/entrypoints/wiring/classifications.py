"""Puts the export of the classifications together (modules.classifications).

Zooniverse and Trapper are still core/, not modules: their side of the export is here until they are."""
from __future__ import annotations

from collections.abc import Iterator
from functools import cache

from dishka import Provider, Scope, provide

from wildintel_zooniverse.core.services import trapper_service, zooniverse_service
from wildintel_zooniverse.core.services.subject_media import media_id_of
from wildintel_zooniverse.entrypoints.wiring.settings import settings_service
from wildintel_zooniverse.modules.classifications.application.use_cases import ClassificationsExportUseCases
from wildintel_zooniverse.modules.classifications.domain.export import TrapperSource
from wildintel_zooniverse.modules.classifications.domain.ports import (
    ClassificationsExportService, TrapperObservations, ZooniverseExports,
)
from wildintel_zooniverse.modules.classifications.infrastructure.export_folders import ExportFolders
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


class _Trapper(TrapperObservations):
    def by_deployment(self, source: TrapperSource) -> Iterator[tuple[str, dict[int, list[int]]]]:
        return trapper_service.observation_index_stream(source.url, source.username, source.password, source.selection)


@cache
def export_service() -> ClassificationsExportService:
    """Also for the command line, which has no container to ask."""
    return ClassificationsExportUseCases(
        _Zooniverse(), _Trapper(), WebDownloads(), ExportFolders(), settings_service(),
        lambda: folders.get_app_documents_dir(), media_id_of,
    )


class ClassificationsProvider(Provider):
    scope = Scope.APP

    @provide
    def export(self) -> ClassificationsExportService:
        return export_service()
