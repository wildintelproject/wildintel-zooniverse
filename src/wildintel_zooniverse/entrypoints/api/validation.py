"""/api/validation — validation & audit of a Zooniverse subject set (the
Utils page; modules.validation)."""
from __future__ import annotations

import json
import logging
from collections.abc import Iterator

from dishka.integrations.fastapi import DishkaSyncRoute, FromDishka
from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from wildintel_zooniverse.entrypoints.api import problems
from wildintel_zooniverse.entrypoints.api import upload
from wildintel_zooniverse.entrypoints.api import zooniverse
from wildintel_zooniverse.entrypoints.api import trapper
from wildintel_zooniverse.core.schemas.requests import ValidateSubjectSetRequest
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
) -> StreamingResponse:
    """Validates the subject set, as NDJSON (see
    ValidationService.validate_stream for its lines), then {"type":
    "error", "detail": ...} if something fails midway. A missing subject
    set, bad credentials or a failing connection is still a plain HTTP
    error."""
    zoo_creds = zooniverse._resolve(req)
    comparison = None
    if req.trapper is not None:
        t = req.trapper
        url, username, password = trapper._resolve(t.model_copy(update={"url": t.url or t.selection.url}))
        comparison = TrapperComparison(url, username, password, t.selection, t.criteria)
    try:
        events = validation.validate_stream(zoo_creds, req.subject_set_id, comparison)
    except Exception as exc:
        logger.warning("Validation failed to start: %s", exc, exc_info=debugging())
        raise upload._http_exc(exc) from exc

    recorder = Recorder("validation", {
        "subject_set_id": req.subject_set_id, "compared": req.trapper is not None,
        **(selection_parameters(req.trapper.selection) if req.trapper else {}),
    })

    def lines() -> Iterator[str]:
        try:
            for event in events:
                recorder.feed(event)
                yield json.dumps(event) + "\n"
        except Exception as exc:
            logger.warning("Validation failed midway: %s", exc, exc_info=debugging())
            detail = upload._http_exc(exc).detail
            recorder.fail(str(detail))
            yield problems.stream_error(exc, detail)
        finally:
            events.close()
            reports.save_run(recorder)

    return StreamingResponse(lines(), media_type="application/x-ndjson")
