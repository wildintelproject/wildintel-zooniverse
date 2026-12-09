# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""
WildINTEL Zooniverse — FastAPI backend entry point.

Creates the app, registers middleware and routers, mounts the built frontend.
"""
import sys
from pathlib import Path

from dishka.integrations.fastapi import setup_dishka
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from wildintel_zooniverse.entrypoints.api import (
    app_settings, backup, camtrapdp, export, health, metadata, problems, reports, sessions, trapper, upload, validation, zooniverse,
)
from wildintel_zooniverse.entrypoints.wiring.container import app_container
from wildintel_zooniverse.web.access import LocalAccess
from wildintel_zooniverse.web.settings import configure_logging, settings

configure_logging()

app = FastAPI(title="WildINTEL Zooniverse API", responses=problems.RESPONSES)
# Every error as a problem detail (RFC 9457): see entrypoints/api/problems.py.
problems.install(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)
# Added last, so it runs first: only this computer's names, and — when the app was started with a token — only who has its cookie.
app.add_middleware(LocalAccess, allowed_hosts=settings.allowed_hosts)

for _router in [
    health.router, trapper.router, zooniverse.router, sessions.router, upload.router, app_settings.router,
    validation.router, metadata.router, export.router, reports.router, backup.router, camtrapdp.router,
]:
    app.include_router(_router)

# The modules, given to the routers that ask for them as FromDishka[...] (see entrypoints/wiring).
setup_dishka(app_container(), app)


def _static_dir() -> Path | None:
    if getattr(sys, "frozen", False):
        candidate = Path(sys._MEIPASS) / "static"  # type: ignore[attr-defined]
    else:
        # src/wildintel_zooniverse/web/main.py → the repository's frontend/dist
        candidate = Path(__file__).resolve().parents[3] / "frontend" / "dist"
    return candidate if candidate.exists() else None


_sd = _static_dir()
if _sd is not None:
    app.mount("/", StaticFiles(directory=str(_sd), html=True), name="static")
