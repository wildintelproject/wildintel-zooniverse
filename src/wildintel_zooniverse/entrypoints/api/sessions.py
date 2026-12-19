# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""/api/sessions — the wizard's runs that can be resumed (modules.sessions)."""
from collections.abc import Callable, Mapping

from dishka.integrations.fastapi import DishkaSyncRoute, FromDishka
from fastapi import APIRouter, HTTPException

from wildintel_zooniverse.entrypoints.api.api_schemas import SaveCriteriaRequest, SaveDestinationRequest, SaveSelectionRequest, StatusAnswer
from wildintel_zooniverse.modules.sessions.infrastructure.api_schemas import ManifestAnswer, SaveMediaListsRequest
from wildintel_zooniverse.modules.sessions.domain.ports import SessionMissing, SessionsService

router = APIRouter(prefix="/api/sessions", tags=["sessions"], route_class=DishkaSyncRoute)


def _or_404(save: Callable[[], Mapping[str, object]]) -> dict:
    try:
        return dict(save())
    except SessionMissing as exc:
        raise HTTPException(404, str(exc)) from exc


@router.get("", response_model=list[ManifestAnswer], response_model_exclude_unset=True)
def list_sessions(sessions: FromDishka[SessionsService]) -> list[dict]:
    """Unfinished runs, newest first — offered on startup to resume."""
    return [dict(manifest) for manifest in sessions.list()]


@router.post("/selection", response_model=ManifestAnswer, response_model_exclude_unset=True)
def save_selection(req: SaveSelectionRequest, sessions: FromDishka[SessionsService]) -> dict:
    """Saves the chosen images (Trapper selection) into this run's session, creating it on the first call."""
    return _or_404(lambda: sessions.save_selection(
        req.task_id, task=req.task, source_type=req.source_type, selection=req.selection.model_dump()))


@router.post("/criteria", response_model=ManifestAnswer, response_model_exclude_unset=True)
def save_criteria(req: SaveCriteriaRequest, sessions: FromDishka[SessionsService]) -> dict:
    """Saves the upload criteria into an existing session."""
    return _or_404(lambda: sessions.save_criteria(req.task_id, req.criteria.model_dump()))


@router.post("/destination", response_model=ManifestAnswer, response_model_exclude_unset=True)
def save_destination(req: SaveDestinationRequest, sessions: FromDishka[SessionsService]) -> dict:
    """Saves the Zooniverse destination into an existing session."""
    return _or_404(lambda: sessions.save_destination(req.task_id, req.destination.model_dump()))


@router.post("/media-lists", response_model=ManifestAnswer, response_model_exclude_unset=True)
def save_media_lists(req: SaveMediaListsRequest, sessions: FromDishka[SessionsService]) -> dict:
    """Saves the upload's whitelist/blacklist of Trapper media ids."""
    return _or_404(lambda: sessions.save_media_lists(req.task_id, include=req.include, exclude=req.exclude))


@router.delete("/{task_id}", response_model=StatusAnswer, response_model_exclude_unset=True)
def discard(task_id: str, sessions: FromDishka[SessionsService]) -> dict:
    sessions.discard(task_id)
    return {"status": "discarded"}
