# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""/api/validation — validation & audit of a Zooniverse subject set (the
Utils page; modules.validation)."""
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
from wildintel_zooniverse.entrypoints.api.api_schemas import ValidateSubjectSetRequest
from wildintel_zooniverse.modules.validation.domain.ports import ValidationService
from wildintel_zooniverse.modules.validation.domain.report import TrapperComparison
from wildintel_zooniverse.shared.logging_setup import debugging
from wildintel_zooniverse.modules.reports.domain.ports import ReportsService
from wildintel_zooniverse.modules.reports.domain.report import Recorder, selection_parameters

router = APIRouter(prefix="/api/validation", tags=["validation"], route_class=DishkaSyncRoute)
logger = logging.getLogger(__name__)


@router.post("/subject-set")
def validate_subject_set(
    req: ValidateSubjectSetRequest, reports: FromDishka[ReportsService], validation: FromDishka[ValidationService],
    trapper_service: FromDishka[TrapperService], zooniverse_service: FromDishka[ZooniverseService],
) -> StreamingResponse:
    """Validates the subject set, as NDJSON (see
    ValidationService.validate_stream for its lines), then {"type":
    "error", "detail": ...} if something fails midway. A missing subject
    set, bad credentials or a failing connection is still a plain HTTP
    error."""
    zoo_creds = zooniverse.resolve(zooniverse_service, req)
    comparison = None
    if req.trapper is not None:
        t = req.trapper
        url, username, password = trapper.resolve(trapper_service, t.model_copy(update={"url": t.url or t.selection.url}))
        comparison = TrapperComparison(url, username, password, t.selection.to_domain(), t.criteria.to_domain())
    try:
        events = validation.validate_stream(zoo_creds, req.subject_set_id, comparison)
    except Exception as exc:
        logger.warning("Validation failed to start: %s", exc, exc_info=debugging())
        raise http_error(exc) from exc

    recorder = Recorder("validation", {
        "subject_set_id": req.subject_set_id, "compared": req.trapper is not None,
        **(selection_parameters(req.trapper.selection.to_domain()) if req.trapper else {}),
    })

    def lines() -> Iterator[str]:
        try:
            for event in events:
                recorder.feed(event)
                yield json.dumps(event) + "\n"
        except Exception as exc:
            logger.warning("Validation failed midway: %s", exc, exc_info=debugging())
            detail = status_and_words(exc)[1]
            recorder.fail(str(detail))
            yield problems.stream_error(exc, detail)
        finally:
            events.close()
            reports.save_run(recorder)

    return StreamingResponse(lines(), media_type="application/x-ndjson")
