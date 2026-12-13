# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""FastAPI router — health check and version info."""
from __future__ import annotations

from dishka.integrations.fastapi import DishkaSyncRoute, FromDishka
from fastapi import APIRouter

from wildintel_zooniverse.modules.updates.domain.ports import UpdatesService
from wildintel_zooniverse.shared.version import current_version

router = APIRouter(tags=["health"], route_class=DishkaSyncRoute)


@router.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@router.get("/api/version")
def version() -> dict:
    return {"current": current_version()}


@router.get("/api/version/check")
def check_for_update(updates: FromDishka[UpdatesService]) -> dict:
    """Whether a newer release exists on GitHub. "error" is set when that couldn't be found out (offline, GitHub's rate
    limit...) — distinct from "up to date", so the UI can offer a retry."""
    return dict(updates.check())
