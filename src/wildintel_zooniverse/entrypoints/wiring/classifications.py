"""Puts the export of the classifications together (modules.classifications)."""
from __future__ import annotations

from functools import cache

from dishka import Provider, Scope, provide

from wildintel_zooniverse.entrypoints.wiring.settings import settings_service
from wildintel_zooniverse.entrypoints.wiring.trapper import trapper_api
from wildintel_zooniverse.entrypoints.wiring.zooniverse import zooniverse_api
from wildintel_zooniverse.modules.classifications.application.use_cases import ClassificationsExportUseCases
from wildintel_zooniverse.modules.classifications.domain.ports import (
    ClassificationsExportService,
)
from wildintel_zooniverse.modules.classifications.infrastructure.export_folders import ExportFolders
from wildintel_zooniverse.modules.classifications.infrastructure.trapper_observations import TrapperObservationsOfTrapper
from wildintel_zooniverse.modules.classifications.infrastructure.web_downloads import WebDownloads
from wildintel_zooniverse.modules.classifications.infrastructure.zooniverse_exports import ZooniverseExportsOfZooniverse
from wildintel_zooniverse.shared import folders


@cache
def export_service() -> ClassificationsExportService:
    """Also for the command line, which has no container to ask."""
    return ClassificationsExportUseCases(
        ZooniverseExportsOfZooniverse(zooniverse_api()), TrapperObservationsOfTrapper(trapper_api()), WebDownloads(), ExportFolders(), settings_service(),
        lambda: folders.get_app_documents_dir(),
    )


class ClassificationsProvider(Provider):
    scope = Scope.APP

    @provide
    def export(self) -> ClassificationsExportService:
        return export_service()
