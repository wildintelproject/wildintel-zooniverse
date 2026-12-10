# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""/api/trapper — Trapper navigation (research project -> classification
project -> collection -> deployments). No server-side session: every
endpoint resolves credentials fresh (modules.trapper)."""
import json
import logging
from collections.abc import Iterator

from dishka.integrations.fastapi import DishkaSyncRoute, FromDishka
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from wildintel_zooniverse.entrypoints.error_messages import status_and_words
from wildintel_zooniverse.entrypoints.api.errors import call
from wildintel_zooniverse.entrypoints.api import problems
from wildintel_zooniverse.entrypoints.api.api_schemas import (
    ClassificationProjectsRequest, CollectionsRequest, DeploymentsRequest, TrapperCredentials, UploadPreviewRequest,
)
from wildintel_zooniverse.modules.trapper.domain.ports import TrapperService
from wildintel_zooniverse.shared.logging_setup import debugging

router = APIRouter(prefix="/api/trapper", tags=["trapper"], route_class=DishkaSyncRoute)
logger = logging.getLogger(__name__)


def resolve(trapper: TrapperService, req: TrapperCredentials) -> tuple[str, str, str]:
    try:
        return trapper.resolve_credentials(req.url, req.username, req.password)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@router.get("/config")
def get_config(trapper: FromDishka[TrapperService]) -> dict:
    """Saved Trapper connection defaults — never the password itself."""
    return dict(trapper.connection_defaults())


@router.post("/test-connection")
def test_connection(req: TrapperCredentials, trapper: FromDishka[TrapperService], save: bool = True) -> dict:
    """Checks the credentials, and saves them to settings.toml once they
    work — so they needn't be retyped — unless `save` is false (the settings
    page, which has its own Save button)."""
    url, username, password = resolve(trapper, req)
    result = call(lambda: trapper.test_connection(url, username, password), "Trapper")
    if save:
        trapper.save_credentials(url, username, password)
    return dict(result)


@router.post("/research-projects")
def research_projects(req: TrapperCredentials, trapper: FromDishka[TrapperService]) -> dict:
    url, username, password = resolve(trapper, req)
    return {"results": call(lambda: trapper.list_research_projects(url, username, password), "Trapper")}


@router.post("/classification-projects")
def classification_projects(req: ClassificationProjectsRequest, trapper: FromDishka[TrapperService]) -> dict:
    url, username, password = resolve(trapper, req)
    return {"results": call(
        lambda: trapper.list_classification_projects(url, username, password, req.research_project_pk), "Trapper")}


@router.post("/collections")
def collections(req: CollectionsRequest, trapper: FromDishka[TrapperService]) -> dict:
    url, username, password = resolve(trapper, req)
    return {"results": call(
        lambda: trapper.list_collections(url, username, password, req.classification_project_pk), "Trapper")}


@router.post("/deployments")
def deployments(req: DeploymentsRequest, trapper: FromDishka[TrapperService]) -> dict:
    url, username, password = resolve(trapper, req)
    return {"results": call(
        lambda: trapper.list_deployments(url, username, password, req.research_project_pk, req.collection_pk), "Trapper")}


@router.post("/upload-preview")
def upload_preview(req: UploadPreviewRequest, trapper: FromDishka[TrapperService]) -> StreamingResponse:
    """How many of the selection's images the upload criteria keep, as
    NDJSON: one {"type": "deployment", ...counts} line per deployment as
    soon as it's counted, then {"type": "done"} — or {"type": "error",
    "detail": ...} if Trapper fails midway (the 200 is already sent by then).
    A bad connection or collection is still a plain HTTP error."""
    url, username, password = resolve(trapper, req)
    summaries = call(lambda: trapper.preview_stream(
        url, username, password, req.selection.to_domain(), req.criteria.to_domain(), detail=req.detail, task_id=req.task_id,
    ), "Trapper")

    def lines() -> Iterator[str]:
        try:
            for summary in summaries:
                yield json.dumps({"type": "deployment", **summary}) + "\n"
        except Exception as exc:
            logger.warning("Trapper call failed: %s", exc, exc_info=debugging())
            yield problems.stream_error(exc, status_and_words(exc)[1])
            return
        finally:
            summaries.close()  # a client that leaves midway stops the counting now, not when the generator is collected
        yield json.dumps({"type": "done"}) + "\n"

    return StreamingResponse(lines(), media_type="application/x-ndjson")
