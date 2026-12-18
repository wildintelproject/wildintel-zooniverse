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


def test_the_openapi_is_written_where_the_frontend_reads_it_and_with_the_same_line_endings_everywhere(tmp_path, monkeypatch):
    from wildintel_zooniverse.web import openapi
    monkeypatch.setattr(openapi, "FILE", tmp_path / "openapi.json")
    assert openapi.write() == tmp_path / "openapi.json"
    written = (tmp_path / "openapi.json").read_bytes()
    assert written == openapi.schema_text().encode("utf-8") and b"\r" not in written and written.endswith(b"}\n")


def test_the_openapi_the_frontend_makes_its_types_from_is_up_to_date():
    """#173: ``frontend/openapi.json`` is the OpenAPI of the routes. When a route changes, ``wzcli frontend types`` makes it again — and, from
    it, ``frontend/src/api.generated.ts``, which CI checks too."""
    from wildintel_zooniverse.web import openapi
    assert openapi.FILE.read_text(encoding="utf-8") == openapi.schema_text(), "frontend/openapi.json is out of date: run `wzcli frontend types`"
