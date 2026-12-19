# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""
WildINTEL Zooniverse — FastAPI backend entry point.

Creates the app, registers middleware and routers, mounts the built frontend.
"""
import sys
from pathlib import Path

from dishka import Container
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

ROUTERS = (
    health.router, trapper.router, zooniverse.router, sessions.router, upload.router, app_settings.router,
    validation.router, metadata.router, export.router, reports.router, backup.router, camtrapdp.router,
)


def _static_dir() -> Path | None:
    if getattr(sys, "frozen", False):
        candidate = Path(sys._MEIPASS) / "static"  # type: ignore[attr-defined]
    else:
        # src/wildintel_zooniverse/web/main.py → the repository's frontend/dist
        candidate = Path(__file__).resolve().parents[3] / "frontend" / "dist"
    return candidate if candidate.exists() else None


def create_app(container: Container) -> FastAPI:
    """Makes the app: the errors as problem details, the middleware, the routers, the modules for the routers and the built frontend.

    Args:
        container: The modules, given to the routers that ask for them as ``FromDishka[...]`` (see entrypoints/wiring).

    Returns:
        The app.
    """
    app = FastAPI(title="WildINTEL Zooniverse API", responses=problems.RESPONSES)
    problems.install(app)         # every error as a problem detail (RFC 9457): see entrypoints/api/problems.py
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    # Added last, so it runs first: only this computer's names, and — when the app was started with a token — only who has its cookie.
    app.add_middleware(LocalAccess, allowed_hosts=settings.allowed_hosts)
    for router in ROUTERS:
        app.include_router(router)
    setup_dishka(container, app)

    static_dir = _static_dir()
    if static_dir is not None:
        app.mount("/", StaticFiles(directory=str(static_dir), html=True), name="static")
    return app


configure_logging()
app = create_app(app_container())
