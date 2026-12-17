# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Trapper through wildintel-trapper-sdk (module trapper_client), WildINTEL's own, the one wildintel-publisher uses.

No server-side session: every connection is made from fresh credentials. The deployments of a collection are the research
project's own that actually have images in it (the SDK's deployments.where_by_collection_with_counts) — stricter than
wildintel-tools' "deployment_id starts with <collection>-" rule, which also lists deployments with no images in it."""
from __future__ import annotations

import logging
import re
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import cast

import httpx
from trapper_client import TrapperClient, err
from trapper_client.schemas.classifications import ClassificationProject as SdkClassificationProject
from trapper_client.schemas.research_projects import ResearchProject as SdkResearchProject
from trapper_client.schemas.species import Species as SdkSpecies

from wildintel_zooniverse.modules.trapper.domain.records import ClassificationProject, CollectionInfo, DeploymentInfo, ResearchProject
from wildintel_zooniverse.modules.trapper.domain import imports
from wildintel_zooniverse.modules.trapper.domain.errors import ImportFailed, ImportTimedOut
from wildintel_zooniverse.modules.trapper.domain import errors

from wildintel_zooniverse.modules.trapper.domain.ports import TrapperConnection, TrapperServer
from wildintel_zooniverse.shared.sampling import Candidate

logger = logging.getLogger(__name__)

# Page size for every listing — the SDK's where() walks every page lazily, this is only the batch size.
LIST_PAGE_SIZE = 200
# Batch size for a deployment's media and observations — far more rows. Trapper's media endpoint ignores it and returns
# every row in one page.
MEDIA_PAGE_SIZE = 1000

# The SDK's and the network's errors, as the domain's: the first class that fits.
_ERRORS = (
    (err.UnauthorizedError, errors.TrapperUnauthorized),
    (err.ForbiddenError, errors.TrapperForbidden),
    (err.NotFoundError, errors.TrapperNotFound),
    (err.ServerError, errors.TrapperFailed),
    (err.APIError, errors.TrapperError),
    (httpx.ConnectError, errors.TrapperUnreachable),
    (httpx.TimeoutException, errors.TrapperTimedOut),
    (httpx.HTTPError, errors.TrapperError),
)


def _one_line(exc: Exception) -> str:
    """What Trapper said of a failed import as one readable line: its unhandled errors come as a whole HTML page."""
    text = str(exc)
    if "<html" in text.lower() or "<!doctype" in text.lower():
        status = re.search(r"status (\d+)", text)
        return (f"Trapper failed with an internal error{f' (HTTP {status[1]})' if status else ''}, not a validation "
                "message — usually a row it can't handle, e.g. a scientificName missing from the project's species. "
                "Check the CSV and Trapper's log.")
    return imports.shortened(text)


@contextmanager
def _translated() -> Iterator[None]:
    try:
        yield
    except (err.APIError, httpx.HTTPError) as exc:
        raise next(ours for theirs, ours in _ERRORS if isinstance(exc, theirs))(str(exc)) from exc


def _client(url: str, username: str, password: str, timeout: int | None = None) -> TrapperClient:
    logger.debug("Trapper client for %s as %s", url, username)
    base_url = url.rstrip("/")
    if timeout:
        return TrapperClient(base_url=base_url, user_name=username, user_password=password, timeout=timeout)
    return TrapperClient(base_url=base_url, user_name=username, user_password=password)  # the SDK's own timeout


def _iso(value) -> str | None:
    return value.isoformat() if hasattr(value, "isoformat") else value


class SdkConnection(TrapperConnection):
    def __init__(self, client: TrapperClient) -> None:
        self._client = client

    @_translated()
    def count_research_projects(self) -> int:
        # a one-item page: its pagination still says how many there are
        return self._client.research_projects.get(page=1, page_size=1).pagination.count

    @_translated()
    def research_projects(self) -> list[ResearchProject]:
        # the SDK types what it lists as a model or a plain dict; these are models
        projects = cast("Iterator[SdkResearchProject]", self._client.research_projects.where(page_size=LIST_PAGE_SIZE))
        return [{"pk": p.pk, "name": p.name or f"#{p.pk}", "acronym": p.acronym} for p in projects]

    @_translated()
    def classification_projects(self, research_project_pk: int) -> list[ClassificationProject]:
        projects = cast("Iterator[SdkClassificationProject]", self._client.classification_projects.where(
            research_project=research_project_pk, page_size=LIST_PAGE_SIZE))
        return [{"pk": p.pk, "name": p.name, "is_active": p.is_active} for p in projects]

    def _links(self, classification_project_pk: int) -> list:
        return self._client.classification_projects.get_all_project_collections(
            classification_project_pk, page_size=LIST_PAGE_SIZE).results

    @_translated()
    def collections(self, classification_project_pk: int) -> list[CollectionInfo]:
        return [
            {
                # The collection's own pk — the classification project's entry for it has a pk of its own too.
                "pk": c.collection_pk, "name": c.name, "status": c.status,
                "total_count": c.total_count, "classified_count": c.classified_count,
                "approved_count": c.approved_count,
            }
            for c in self._links(classification_project_pk)
        ]

    @_translated()
    def deployments(self, research_project_pk: int, collection_pk: int) -> list[DeploymentInfo]:
        pairs = self._client.deployments.where_by_collection_with_counts(
            collection_pk, research_project=research_project_pk, page_size=LIST_PAGE_SIZE)
        return [
            {
                "pk": d.pk, "deployment_id": d.deployment_id or f"#{d.pk}", "location_id": d.location_id,
                "start_date": _iso(d.start_date), "end_date": _iso(d.end_date), "image_count": count,
            }
            for d, count in pairs
        ]

    @_translated()
    def collection_link(self, classification_project_pk: int, collection_pk: int) -> int | None:
        return next((link.pk for link in self._links(classification_project_pk) if link.collection_pk == collection_pk), None)

    def _media(self, project_pk: int, link_pk: int, deployment_pk: int):
        # private_human/private_vehicle=False, as wildintel-tools asks: Trapper would otherwise mark images with
        # humans/vehicles non-public (no downloadable URL) — the middle-sequence filter decides about them.
        return self._client.classification_media.where_project_media(
            project_pk, collection=link_pk, deployment=deployment_pk,
            private_human="False", private_vehicle="False", page_size=MEDIA_PAGE_SIZE,
        )

    @_translated()
    def images(self, project_pk: int, link_pk: int, deployment_pk: int) -> list[Candidate]:
        by_media: dict[int, Candidate] = {}
        for m in self._media(project_pk, link_pk, deployment_pk):
            by_media[m.mediaID] = Candidate(
                media_id=m.mediaID, deployment_id=m.deploymentID, timestamp=m.timestamp, public=m.filePublic,
                file_url=str(m.filePath) if m.filePath else None, file_name=m.fileName,
            )
        for obs in self._client.classification_results.where_project_results(
            project_pk, collection=link_pk, deployment=deployment_pk, page_size=MEDIA_PAGE_SIZE,
        ):
            candidate = by_media.get(obs.mediaID)
            if candidate is not None and obs.observationType:
                candidate.observation_types.add(obs.observationType)
        return list(by_media.values())

    @_translated()
    def media_names(self, project_pk: int, link_pk: int, deployment_pk: int) -> dict[int, str]:
        return {m.mediaID: m.fileName for m in self._media(project_pk, link_pk, deployment_pk)}

    @_translated()
    def observation_ids(self, project_pk: int, link_pk: int, deployment_pk: int) -> dict[int, list[int]]:
        # in Trapper's own format (camtrapdp=False), the one that carries each row's _id
        by_media: dict[int, list[int]] = {}
        for obs in self._client.classification_results.where_project_results(
            project_pk, collection=link_pk, deployment=deployment_pk, camtrapdp="False", page_size=MEDIA_PAGE_SIZE,
        ):
            by_media.setdefault(obs.mediaID, []).append(obs.id)
        return by_media

    @_translated()
    def check_project(self, classification_project_pk: int) -> None:
        self._client.classification_projects.get_project_collections(classification_project_pk, page=1, page_size=1)

    @_translated()
    def species(self) -> set[str]:
        found = cast("Iterator[SdkSpecies]", self._client.species.where(page_size=500))
        return {name for sp in found if (name := getattr(sp, "latin_name", None))}

    @_translated()
    def import_file(self, classification_project_pk: int, path: Path, *, approve: bool) -> tuple[str | None, str | None]:
        try:
            result = self._client.classification_results.import_classifications(
                project_id=classification_project_pk, file=path,
                approve=approve, import_bboxes=False,
                import_expert_classifications=True, import_ai_classifications=False,
                # A timeout isn't retried: the file may be imported by then, and sending it again only loads Trapper.
                retry_attempts=1,
            )
        except httpx.TimeoutException as exc:
            raise ImportTimedOut(str(exc)) from exc
        except Exception as exc:
            raise ImportFailed(_one_line(exc)) from exc
        data = getattr(result, "data", None)
        return getattr(data, "message", None), getattr(data, "task_id", None)


class SdkTrapperServer(TrapperServer):
    @_translated()
    def connect(self, url: str, username: str, password: str, timeout: int | None = None) -> TrapperConnection:
        return SdkConnection(_client(url, username, password, timeout) if timeout else _client(url, username, password))
