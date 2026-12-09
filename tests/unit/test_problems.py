# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Every error of the API is a problem detail (RFC 9457), and each kind is told in docs/errors.md."""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from wildintel_zooniverse.entrypoints.api import problems


def _client() -> TestClient:
    from wildintel_zooniverse.web.main import app
    return TestClient(app)


def test_what_a_module_refuses_is_a_problem_of_its_kind():
    answer = _client().get("/api/reports/not-a-report")
    assert answer.status_code == 404 and answer.headers["content-type"] == problems.MEDIA_TYPE
    body = answer.json()
    assert body["type"].endswith("/errors/#report-missing") and body["instance"] == "/api/reports/not-a-report"
    assert body["title"] == "The report is not there" and "isn't a report" in body["detail"]


def test_a_request_that_does_not_match_its_schema_is_a_problem_too():
    body = _client().delete("/api/reports?older_than_days=x").json()
    assert body["type"].endswith("#invalid-request") and body["status"] == 422 and body["errors"]


def test_a_stream_that_fails_ends_with_its_problem():
    line = problems.stream_error(RuntimeError("boom"), "boom")
    assert '"type": "error"' in line and "#server-error" in line and line.endswith("\n")


@pytest.mark.parametrize("slug", sorted({k.slug for k in [*problems.KINDS.values(), *problems.OWN_KINDS]}))
def test_each_kind_has_its_entry_in_the_documentation(slug):
    docs = Path(__file__).resolve().parents[2] / "docs" / "errors.md"
    assert f"{{ #{slug} }}" in docs.read_text(encoding="utf-8")
