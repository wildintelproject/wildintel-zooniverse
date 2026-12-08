"""/api/zooniverse — Zooniverse destination (connection -> project -> subject
set), and downloading subject sets (the Utils page). No server-side
session: every endpoint resolves credentials fresh (modules.zooniverse)."""
from __future__ import annotations

import json
import logging
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import TypeVar

import requests
from dishka.integrations.fastapi import DishkaSyncRoute, FromDishka
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from panoptes_client.panoptes import PanoptesAPIException

from wildintel_zooniverse.entrypoints.api import problems
from wildintel_zooniverse.core.schemas.requests import (
    DownloadSubjectSetsRequest, LookupSubjectsRequest, SubjectSetPageRequest, SubjectSetsRequest, WorkflowExportRequest,
    WorkflowsRequest, ZooniverseCredentials,
)
from wildintel_zooniverse.entrypoints.wiring.zooniverse import zooniverse_api
from wildintel_zooniverse.modules.zooniverse.domain.ports import SubjectDownloadsService, ZooniverseService
from wildintel_zooniverse.modules.classifications.domain import registry
from wildintel_zooniverse.shared.id_lists import IdLists
from wildintel_zooniverse.shared.logging_setup import debugging
from wildintel_zooniverse.modules.reports.domain.ports import ReportsService
from wildintel_zooniverse.modules.reports.domain.report import Recorder, lists_parameters

router = APIRouter(prefix="/api/zooniverse", tags=["zooniverse"], route_class=DishkaSyncRoute)
logger = logging.getLogger(__name__)

T = TypeVar("T")


def _http_exc(exc: Exception) -> HTTPException:
    if isinstance(exc, PanoptesAPIException) and "invalid email or password" in str(exc).lower():
        return HTTPException(401, "Incorrect Zooniverse username or password.")
    if isinstance(exc, requests.ConnectionError):
        return HTTPException(502, f"Could not connect to Zooniverse: {exc}")
    if isinstance(exc, requests.Timeout):
        return HTTPException(504, f"Timed out connecting to Zooniverse: {exc}")
    return HTTPException(400, str(exc))


def _resolve(req: ZooniverseCredentials) -> tuple[str, str]:
    try:
        return zooniverse_api().resolve_credentials(req.username, req.password)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


def _call(fn: Callable[[], T]) -> T:
    try:
        return fn()
    except Exception as exc:
        logger.warning("Zooniverse call failed: %s", exc, exc_info=debugging())
        raise _http_exc(exc) from exc


@router.get("/config")
def get_config(zooniverse: FromDishka[ZooniverseService]) -> dict:
    """Saved Zooniverse username — never the password itself."""
    return zooniverse.connection_defaults()


@router.post("/test-connection")
def test_connection(req: ZooniverseCredentials, zooniverse: FromDishka[ZooniverseService], save: bool = True) -> dict:
    """Checks the credentials, and saves them to settings.toml once they work
    — unless `save` is false (the settings page, which has its own Save button)."""
    username, password = _resolve(req)
    result = _call(lambda: zooniverse.test_connection(username, password))
    if save:
        zooniverse.save_credentials(username, password)
    return result


@router.post("/projects")
def projects(req: ZooniverseCredentials, zooniverse: FromDishka[ZooniverseService]) -> dict:
    username, password = _resolve(req)
    return {"results": _call(lambda: zooniverse.list_projects(username, password))}


@router.post("/subject-sets")
def subject_sets(req: SubjectSetsRequest, zooniverse: FromDishka[ZooniverseService]) -> dict:
    username, password = _resolve(req)
    return {"results": _call(lambda: zooniverse.list_subject_sets(username, password, req.project_id))}


@router.post("/workflows")
def workflows(req: WorkflowsRequest, zooniverse: FromDishka[ZooniverseService]) -> dict:
    """The project's workflows — "exportable" when the app knows how to
    turn its classifications into observations (modules.classifications)."""
    username, password = _resolve(req)
    results = _call(lambda: zooniverse.list_workflows(username, password, req.project_id))
    return {"results": [{**w, "exportable": registry.supported(w["id"])} for w in results]}


@router.post("/workflow-export")
def workflow_export(req: WorkflowExportRequest, zooniverse: FromDishka[ZooniverseService]) -> dict:
    """The workflow's latest classifications export, if any — its state, when
    it was requested, when its file was made and whether a request is
    pending (never its download URL)."""
    username, password = _resolve(req)
    export = _call(lambda: zooniverse.classifications_export(username, password, req.workflow_id))
    return {"export": export and {k: export[k] for k in ("state", "pending", "updated_at", "file_date")}}


@router.post("/subjects/lookup")
def lookup_subjects(req: LookupSubjectsRequest, zooniverse: FromDishka[ZooniverseService]) -> dict:
    """Subjects by id — the Subjects utility (wildintel-tools' subjects)."""
    username, password = _resolve(req)
    return _call(lambda: zooniverse.lookup((username, password), req.subject_ids))


@router.post("/subjects/page")
def subject_set_page(req: SubjectSetPageRequest, zooniverse: FromDishka[ZooniverseService]) -> dict:
    """One page of a subject set's subjects — the Subjects utility."""
    username, password = _resolve(req)
    return _call(lambda: zooniverse.page((username, password), req.subject_set_id, req.page))


@router.get("/download-defaults")
def download_defaults(downloads: FromDishka[SubjectDownloadsService]) -> dict:
    return {"output_dir": str(downloads.default_output_dir())}


@router.post("/download-subject-sets")
def download_subject_sets(
    req: DownloadSubjectSetsRequest, reports: FromDishka[ReportsService], downloads: FromDishka[SubjectDownloadsService],
) -> StreamingResponse:
    """Downloads the subject sets' images to a folder, as NDJSON (see
    SubjectDownloadsService.download_stream for its lines), then {"type":
    "error", "detail": ...} if something fails midway. A missing subject
    set, a folder that can't be created, or bad credentials, is still a
    plain HTTP error. The request going away (Stop) stops the download."""
    username, password = _resolve(req)
    output_dir = Path(req.output_dir).expanduser() if req.output_dir and req.output_dir.strip() else (
        downloads.default_output_dir()
    )
    try:
        events = downloads.download_stream(
            (username, password), req.subject_set_ids, output_dir, overwrite=req.overwrite,
            subjects=IdLists.of(req.include_subjects, req.exclude_subjects),
        )
    except OSError as exc:
        raise HTTPException(400, f"Can't use the folder {output_dir}: {exc}") from exc
    except Exception as exc:
        logger.warning("Zooniverse call failed: %s", exc, exc_info=debugging())
        raise _http_exc(exc) from exc

    recorder = Recorder("download_subject_sets", {
        "subject_set_ids": req.subject_set_ids, "folder": str(output_dir), "overwrite": req.overwrite,
        **lists_parameters(req.include_subjects, req.exclude_subjects),
    })

    def lines() -> Iterator[str]:
        try:
            for event in events:
                recorder.feed(event)
                yield json.dumps(event) + "\n"
        except Exception as exc:
            logger.warning("Subject set download failed midway: %s", exc, exc_info=debugging())
            detail = _http_exc(exc).detail
            recorder.fail(str(detail))
            yield problems.stream_error(exc, detail)
        finally:
            events.close()
            reports.save_run(recorder)

    return StreamingResponse(lines(), media_type="application/x-ndjson")
