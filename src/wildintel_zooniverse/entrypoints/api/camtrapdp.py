# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""/api/camtrapdp — a Camtrap DP package as a source of images (modules.camtrapdp)."""
import json
import logging
from collections.abc import Iterator

from dishka.integrations.fastapi import DishkaSyncRoute, FromDishka
from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from wildintel_zooniverse.entrypoints.api import problems
from wildintel_zooniverse.entrypoints.api.api_schemas import CamtrapPreviewRequest
from wildintel_zooniverse.modules.camtrapdp.infrastructure.api_schemas import CamtrapInspectRequest, PackageSummaryAnswer
from wildintel_zooniverse.entrypoints.api.errors import log_foreseen, refusal
from wildintel_zooniverse.entrypoints.error_messages import status_and_words
from wildintel_zooniverse.modules.camtrapdp.domain.ports import CamtrapService

router = APIRouter(prefix="/api/camtrapdp", tags=["camtrapdp"], route_class=DishkaSyncRoute)
logger = logging.getLogger(__name__)


@router.post("/inspect", response_model=PackageSummaryAnswer, response_model_exclude_unset=True)
def inspect(req: CamtrapInspectRequest, packages: FromDishka[CamtrapService]) -> dict:
    """Downloads the package if it is an address, validates it and says what it holds."""
    try:
        return dict(packages.inspect(req.source, req.location.strip()))
    except Exception as exc:
        raise refusal(logger, "Camtrap DP package refused: %s", exc) from exc


@router.post("/preview")
def preview(req: CamtrapPreviewRequest, packages: FromDishka[CamtrapService]) -> StreamingResponse:
    """What the upload criteria keep of each deployment — the same lines as /api/trapper/upload-preview."""
    try:
        summaries = packages.preview_stream(req.selection.to_domain(), req.criteria.to_domain(), detail=req.detail)
    except Exception as exc:
        raise refusal(logger, "Camtrap DP preview failed: %s", exc) from exc

    def lines() -> Iterator[str]:
        try:
            for summary in summaries:
                yield json.dumps({"type": "deployment", **summary}) + "\n"
        except Exception as exc:
            log_foreseen(logger, "Camtrap DP preview failed midway: %s", exc)
            yield problems.stream_error(exc, status_and_words(exc)[1])
            return
        finally:
            summaries.close()  # a client that leaves midway stops the counting now, not when the generator is collected
        yield json.dumps({"type": "done"}) + "\n"

    return StreamingResponse(lines(), media_type="application/x-ndjson")
