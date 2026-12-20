# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""``create_app(container)`` makes the app, as in wildintel-uploader and camtrap-verify: one of its own, with its own container."""
from fastapi.testclient import TestClient

from wildintel_zooniverse.entrypoints.wiring.container import app_container
from wildintel_zooniverse.web.main import app, create_app


def test_create_app_makes_an_app_of_its_own_with_the_routes_of_the_app():
    made = create_app(app_container())
    assert made is not app
    assert {(r.path, tuple(sorted(r.methods))) for r in made.routes if hasattr(r, "methods")} == {
        (r.path, tuple(sorted(r.methods))) for r in app.routes if hasattr(r, "methods")}


def test_the_app_it_makes_answers_through_the_container_it_was_given():
    answer = TestClient(create_app(app_container())).get("/api/health")
    assert answer.status_code == 200 and answer.json() == {"status": "ok"}


def test_a_request_the_access_refuses_is_answered_as_a_problem_by_the_app_it_makes():
    answer = TestClient(create_app(app_container())).get("/api/health", headers={"host": "evil.example"})
    assert answer.status_code == 400 and answer.headers["content-type"].startswith("application/problem+json")
