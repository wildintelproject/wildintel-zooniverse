# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""FastAPI router — exporting Zooniverse classifications as a Trapper
observations CSV (the "Retrieve classifications" task; see
modules.classifications), and importing it into Trapper
(modules.trapper)."""
import json
import logging
from collections.abc import Iterator
from pathlib import Path
from typing import Optional

from dishka.integrations.fastapi import DishkaSyncRoute, FromDishka
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from wildintel_zooniverse.entrypoints.error_messages import status_and_words
from wildintel_zooniverse.modules.trapper.domain.ports import TrapperService
from wildintel_zooniverse.modules.zooniverse.domain.ports import ZooniverseService
from wildintel_zooniverse.entrypoints.api.errors import log_foreseen, refusal
from wildintel_zooniverse.entrypoints.api import problems
from wildintel_zooniverse.entrypoints.api.credentials import resolve_trapper, resolve_zooniverse
from wildintel_zooniverse.shared.desktop import open_folder
from wildintel_zooniverse.entrypoints.api.api_schemas import ExportClassificationsRequest
from wildintel_zooniverse.modules.classifications.infrastructure.api_schemas import ImportToTrapperRequest, OpenedFolderAnswer
from wildintel_zooniverse.modules.trapper.domain.selection import TrapperSource
from wildintel_zooniverse.modules.classifications.domain.ports import ClassificationsExportService
from wildintel_zooniverse.modules.reports.domain.ports import ReportsService
from wildintel_zooniverse.modules.reports.domain.report import Recorder, selection_parameters

router = APIRouter(prefix="/api/export", tags=["export"], route_class=DishkaSyncRoute)
logger = logging.getLogger(__name__)


class OpenFolderRequest(BaseModel):
    # An export's own folder — it has to be inside the export folder.
    path: Optional[str] = None


@router.post("/open-folder", response_model=OpenedFolderAnswer, response_model_exclude_unset=True)
def open_export_folder(exports: FromDishka[ClassificationsExportService], req: OpenFolderRequest | None = None) -> dict:
    """Opens the export folder — or one export's folder inside it — in the
    OS's file manager (a local tool: the backend runs on the user's machine).
    Nothing outside the export folder can be opened."""
    root = exports.default_output_dir().resolve()
    # A relative path is the export folder's own, not the server's working directory's.
    asked = Path(req.path).expanduser() if req and req.path else None
    target = ((asked if asked.is_absolute() else root / asked).resolve() if asked else root)
    if not target.is_relative_to(root):
        raise HTTPException(400, f"{target} isn't inside the export folder {root}.")
    try:
        open_folder(target)
    except OSError as exc:  # anything else is a bug: the unforeseen handler logs it
        logger.warning("Could not open the folder %s: %s", target, exc)
        raise HTTPException(500, f"Could not open the folder {target}: {exc}") from exc
    return {"ok": True, "path": str(target)}


@router.post("/classifications")
def export_classifications(
    req: ExportClassificationsRequest, reports: FromDishka[ReportsService], exports: FromDishka[ClassificationsExportService],
    trapper_service: FromDishka[TrapperService], zooniverse_service: FromDishka[ZooniverseService],
) -> StreamingResponse:
    """Writes the workflow's classifications as a Trapper observations CSV,
    as NDJSON (see ClassificationsExportService.export_stream for its
    lines), then {"type": "error", "detail": ...} if something fails
    midway. A workflow the app can't export, bad credentials, a failing
    connection or a folder that can't be created is still a plain HTTP
    error."""
    zoo_creds = resolve_zooniverse(zooniverse_service, req)
    t = req.trapper
    url, username, password = resolve_trapper(trapper_service, t.model_copy(update={"url": t.url or t.selection.url}))
    selection = t.selection.to_domain()
    source = TrapperSource(url, username, password, selection)
    output_dir = Path(req.output_dir).expanduser() if req.output_dir and req.output_dir.strip() else (
        exports.default_output_dir()
    )
    try:
        events = exports.export_stream(
            zoo_creds, req.workflow_id, source, output_dir,
            regenerate=req.regenerate, save_zoo_annotations=req.save_zoo_annotations, save_raw_export=req.save_raw_export,
            classified_by=(req.classified_by or "").strip() or None, max_file_size_mb=req.max_file_size_mb,
        )
    except OSError as exc:
        raise HTTPException(400, f"Can't use the folder {output_dir}: {exc}") from exc
    except Exception as exc:
        raise refusal(logger, "Export failed to start: %s", exc) from exc

    recorder = Recorder("export_classifications", {
        "workflow_id": req.workflow_id, "regenerate": req.regenerate, "save_zoo_annotations": req.save_zoo_annotations,
        "save_raw_export": req.save_raw_export, **selection_parameters(selection),
    })

    def lines() -> Iterator[str]:
        try:
            for event in events:
                recorder.feed(event)
                yield json.dumps(event) + "\n"
        except Exception as exc:
            log_foreseen(logger, "Export failed midway: %s", exc)
            detail = status_and_words(exc)[1]
            recorder.fail(str(detail))
            yield problems.stream_error(exc, detail)
        finally:
            events.close()
            reports.save_run(recorder)

    return StreamingResponse(lines(), media_type="application/x-ndjson")


@router.post("/import")
def import_to_trapper(req: ImportToTrapperRequest, trapper_service: FromDishka[TrapperService]) -> StreamingResponse:
    """Imports the CSVs into Trapper, one after another, as NDJSON (see
    TrapperService.import_stream for its lines). A file that isn't
    a CSV, bad credentials or a project that can't be reached is a plain
    HTTP error; a file Trapper refuses is reported, and the rest still go."""
    try:
        files = trapper_service.check_files(req.files)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    url, username, password = resolve_trapper(trapper_service, req)
    try:
        events = trapper_service.import_stream(
            (url, username, password), req.classification_project_id, files, approve=req.approve,
        )
    except Exception as exc:
        raise refusal(logger, "Trapper import failed to start: %s", exc) from exc

    def lines() -> Iterator[str]:
        try:
            for event in events:
                yield json.dumps(event) + "\n"
        except Exception as exc:
            log_foreseen(logger, "Trapper import failed midway: %s", exc)
            yield problems.stream_error(exc, status_and_words(exc)[1])
        finally:
            events.close()

    return StreamingResponse(lines(), media_type="application/x-ndjson")
