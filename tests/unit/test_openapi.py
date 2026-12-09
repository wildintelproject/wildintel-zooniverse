# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The API describes itself: /openapi.json, which /docs reads, is generated.

A router with Dishka's route class can't use ``from __future__ import annotations``: the route wraps each endpoint, and FastAPI
can no longer tell what an annotation written as text (``"StreamingResponse"``) means.
"""
from wildintel_zooniverse.web.main import app


def test_the_openapi_is_generated():
    app.openapi_schema = None  # generated again, not what an earlier test left
    paths = app.openapi()["paths"]
    assert "/api/upload/start" in paths
    assert "/api/reports/{report_id}/download" in paths
    body = paths["/api/settings"]["put"]["requestBody"]["content"]["application/json"]["schema"]
    assert body == {"$ref": "#/components/schemas/SettingsBody"}
