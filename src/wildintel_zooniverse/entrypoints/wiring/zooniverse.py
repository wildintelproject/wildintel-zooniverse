"""Puts Zooniverse together (modules.zooniverse)."""
from __future__ import annotations

from functools import cache

from dishka import Provider, Scope, provide

from wildintel_zooniverse.entrypoints.wiring.settings import settings_service
from wildintel_zooniverse.modules.zooniverse.application.downloads import SubjectDownloadUseCases
from wildintel_zooniverse.modules.zooniverse.application.use_cases import ZooniverseUseCases
from wildintel_zooniverse.modules.zooniverse.domain.ports import SubjectDownloadsService, ZooniverseService
from wildintel_zooniverse.modules.zooniverse.infrastructure.http_images import HttpImageDownloads
from wildintel_zooniverse.modules.zooniverse.infrastructure.panoptes import PanoptesServer
from wildintel_zooniverse.shared import folders
from wildintel_zooniverse.shared.retry import RetryPolicy


def _listing_policy() -> RetryPolicy:
    zoo = settings_service().load().ZOONIVERSE
    return RetryPolicy.from_delay(zoo.upload_attempts, zoo.upload_retry_delay)


@cache
def zooniverse_api() -> ZooniverseService:
    """Also for the code still in core/ and cli/, which has no container to ask."""
    return ZooniverseUseCases(PanoptesServer(_listing_policy), settings_service())


@cache
def downloads_api() -> SubjectDownloadsService:
    return SubjectDownloadUseCases(zooniverse_api(), HttpImageDownloads(), settings_service(),
                                   lambda: folders.get_app_documents_dir())


class ZooniverseProvider(Provider):
    scope = Scope.APP

    @provide
    def zooniverse(self) -> ZooniverseService:
        return zooniverse_api()

    @provide
    def downloads(self) -> SubjectDownloadsService:
        return downloads_api()
