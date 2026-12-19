# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""/api/zooniverse — Zooniverse destination (connection -> project -> subject
set), and downloading subject sets (the Utils page). No server-side
session: every endpoint resolves credentials fresh (modules.zooniverse)."""
import json
import logging
from collections.abc import Iterator
from pathlib import Path

from dishka.integrations.fastapi import DishkaSyncRoute, FromDishka
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from wildintel_zooniverse.entrypoints.error_messages import status_and_words
from wildintel_zooniverse.entrypoints.api.errors import call, log_foreseen, refusal
from wildintel_zooniverse.entrypoints.api import problems
from wildintel_zooniverse.entrypoints.api.credentials import resolve_zooniverse
from wildintel_zooniverse.modules.zooniverse.infrastructure.api_schemas import (
    DownloadDefaultsAnswer,
    DownloadSubjectSetsRequest,
    LookupSubjectsRequest,
    ProjectsAnswer,
    SubjectLookupAnswer,
    SubjectPageAnswer,
    SubjectSetPageRequest,
    SubjectSetsAnswer,
    SubjectSetsRequest,
    WorkflowExportAnswer,
    WorkflowExportRequest,
    WorkflowsAnswer,
    WorkflowsRequest,
    ZooniverseAccountAnswer,
    ZooniverseConnectionDefaultsAnswer,
)
from wildintel_zooniverse.shared.credentials import ZooniverseCredentials
from wildintel_zooniverse.modules.zooniverse.domain.ports import SubjectDownloadsService, ZooniverseService
from wildintel_zooniverse.modules.classifications.domain import registry
from wildintel_zooniverse.shared.id_lists import IdLists
from wildintel_zooniverse.modules.reports.domain.ports import ReportsService
from wildintel_zooniverse.modules.reports.domain.report import Recorder, lists_parameters

router = APIRouter(prefix="/api/zooniverse", tags=["zooniverse"], route_class=DishkaSyncRoute)
logger = logging.getLogger(__name__)


@router.get("/config", response_model=ZooniverseConnectionDefaultsAnswer, response_model_exclude_unset=True)
def get_config(zooniverse: FromDishka[ZooniverseService]) -> dict:
    """Saved Zooniverse username — never the password itself."""
    return dict(zooniverse.connection_defaults())


@router.post("/test-connection", response_model=ZooniverseAccountAnswer, response_model_exclude_unset=True)
def test_connection(req: ZooniverseCredentials, zooniverse: FromDishka[ZooniverseService], save: bool = True) -> dict:
    """Checks the credentials, and saves them to settings.toml once they work
    — unless `save` is false (the settings page, which has its own Save button)."""
    username, password = resolve_zooniverse(zooniverse, req)
    result = call(lambda: zooniverse.test_connection(username, password), "Zooniverse")
    if save:
        zooniverse.save_credentials(username, password)
    return dict(result)


@router.post("/projects", response_model=ProjectsAnswer, response_model_exclude_unset=True)
def projects(req: ZooniverseCredentials, zooniverse: FromDishka[ZooniverseService]) -> dict:
    username, password = resolve_zooniverse(zooniverse, req)
    return {"results": call(lambda: zooniverse.list_projects(username, password), "Zooniverse")}


@router.post("/subject-sets", response_model=SubjectSetsAnswer, response_model_exclude_unset=True)
def subject_sets(req: SubjectSetsRequest, zooniverse: FromDishka[ZooniverseService]) -> dict:
    username, password = resolve_zooniverse(zooniverse, req)
    return {"results": call(lambda: zooniverse.list_subject_sets(username, password, req.project_id), "Zooniverse")}


@router.post("/workflows", response_model=WorkflowsAnswer, response_model_exclude_unset=True)
def workflows(req: WorkflowsRequest, zooniverse: FromDishka[ZooniverseService]) -> dict:
    """The project's workflows — "exportable" when the app knows how to
    turn its classifications into observations (modules.classifications)."""
    username, password = resolve_zooniverse(zooniverse, req)
    results = call(lambda: zooniverse.list_workflows(username, password, req.project_id), "Zooniverse")
    return {"results": [{**w, "exportable": registry.supported(w["id"])} for w in results]}


@router.post("/workflow-export", response_model=WorkflowExportAnswer, response_model_exclude_unset=True)
def workflow_export(req: WorkflowExportRequest, zooniverse: FromDishka[ZooniverseService]) -> dict:
    """The workflow's latest classifications export, if any — its state, when
    it was requested, when its file was made and whether a request is
    pending (never its download URL)."""
    username, password = resolve_zooniverse(zooniverse, req)
    export = call(lambda: zooniverse.classifications_export(username, password, req.workflow_id), "Zooniverse")
    return {"export": export and {k: export[k] for k in ("state", "pending", "updated_at", "file_date")}}


@router.post("/subjects/lookup", response_model=SubjectLookupAnswer, response_model_exclude_unset=True)
def lookup_subjects(req: LookupSubjectsRequest, zooniverse: FromDishka[ZooniverseService]) -> dict:
    """Subjects by id — the Subjects utility (wildintel-tools' subjects)."""
    username, password = resolve_zooniverse(zooniverse, req)
    return dict(call(lambda: zooniverse.lookup((username, password), req.subject_ids), "Zooniverse"))


@router.post("/subjects/page", response_model=SubjectPageAnswer, response_model_exclude_unset=True)
def subject_set_page(req: SubjectSetPageRequest, zooniverse: FromDishka[ZooniverseService]) -> dict:
    """One page of a subject set's subjects — the Subjects utility."""
    username, password = resolve_zooniverse(zooniverse, req)
    return dict(call(lambda: zooniverse.page((username, password), req.subject_set_id, req.page), "Zooniverse"))


@router.get("/download-defaults", response_model=DownloadDefaultsAnswer, response_model_exclude_unset=True)
def download_defaults(downloads: FromDishka[SubjectDownloadsService]) -> dict:
    return {"output_dir": str(downloads.default_output_dir())}


@router.post("/download-subject-sets")
def download_subject_sets(
    req: DownloadSubjectSetsRequest, reports: FromDishka[ReportsService], downloads: FromDishka[SubjectDownloadsService],
    zooniverse: FromDishka[ZooniverseService],
) -> StreamingResponse:
    """Downloads the subject sets' images to a folder, as NDJSON (see
    SubjectDownloadsService.download_stream for its lines), then {"type":
    "error", "detail": ...} if something fails midway. A missing subject
    set, a folder that can't be created, or bad credentials, is still a
    plain HTTP error. The request going away (Stop) stops the download."""
    username, password = resolve_zooniverse(zooniverse, req)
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
        raise refusal(logger, "Zooniverse call failed: %s", exc) from exc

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
            log_foreseen(logger, "Subject set download failed midway: %s", exc)
            detail = status_and_words(exc)[1]
            recorder.fail(str(detail))
            yield problems.stream_error(exc, detail)
        finally:
            events.close()
            reports.save_run(recorder)

    return StreamingResponse(lines(), media_type="application/x-ndjson")
