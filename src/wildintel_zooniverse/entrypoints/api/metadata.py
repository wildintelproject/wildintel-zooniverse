# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""/api/metadata — updating a subject set's metadata from Trapper (the
Utils page; modules.metadata)."""
import json
import logging
from collections.abc import Iterator

from dishka.integrations.fastapi import DishkaSyncRoute, FromDishka
from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from wildintel_zooniverse.entrypoints.error_messages import status_and_words
from wildintel_zooniverse.modules.trapper.domain.ports import TrapperService
from wildintel_zooniverse.modules.zooniverse.domain.ports import ZooniverseService
from wildintel_zooniverse.entrypoints.api.errors import http_error
from wildintel_zooniverse.entrypoints.api import problems
from wildintel_zooniverse.entrypoints.api import zooniverse
from wildintel_zooniverse.entrypoints.api import trapper
from wildintel_zooniverse.entrypoints.api.api_schemas import UpdateMetadataRequest
from wildintel_zooniverse.modules.trapper.domain.selection import TrapperSource
from wildintel_zooniverse.modules.metadata.domain.ports import MetadataService
from wildintel_zooniverse.shared.id_lists import IdLists
from wildintel_zooniverse.shared.logging_setup import debugging
from wildintel_zooniverse.modules.reports.domain.ports import ReportsService
from wildintel_zooniverse.modules.reports.domain.report import Recorder, lists_parameters, selection_parameters

router = APIRouter(prefix="/api/metadata", tags=["metadata"], route_class=DishkaSyncRoute)
logger = logging.getLogger(__name__)


@router.post("/update")
def update_metadata(
    req: UpdateMetadataRequest, reports: FromDishka[ReportsService], metadata: FromDishka[MetadataService],
    trapper_service: FromDishka[TrapperService], zooniverse_service: FromDishka[ZooniverseService],
) -> StreamingResponse:
    """Updates — or, as a dry run (the default), only reports what it would
    change in — the subject set's metadata, as NDJSON (see
    MetadataService.update_stream for its lines), then {"type": "error",
    "detail": ...} if something fails midway. The request going away (Stop)
    stops it."""
    zoo_creds = zooniverse.resolve(zooniverse_service, req)
    t = req.trapper
    url, username, password = trapper.resolve(trapper_service, t.model_copy(update={"url": t.url or t.selection.url}))
    selection = t.selection.to_domain()
    source = TrapperSource(url, username, password, selection)
    try:
        events = metadata.update_stream(
            zoo_creds, req.subject_set_id, source, dry_run=req.dry_run,
            subjects=IdLists.of(req.include_subjects, req.exclude_subjects),
        )
    except Exception as exc:
        logger.warning("Metadata update failed to start: %s", exc, exc_info=debugging())
        raise http_error(exc) from exc

    recorder = Recorder("update_metadata", {
        "subject_set_id": req.subject_set_id, "dry_run": req.dry_run, **selection_parameters(selection),
        **lists_parameters(req.include_subjects, req.exclude_subjects),
    })

    def lines() -> Iterator[str]:
        try:
            for event in events:
                recorder.feed(event)
                yield json.dumps(event) + "\n"
        except Exception as exc:
            logger.warning("Metadata update failed midway: %s", exc, exc_info=debugging())
            detail = status_and_words(exc)[1]
            recorder.fail(str(detail))
            yield problems.stream_error(exc, detail)
        finally:
            events.close()
            reports.save_run(recorder)

    return StreamingResponse(lines(), media_type="application/x-ndjson")
