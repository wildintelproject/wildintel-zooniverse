# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""#175: the contract of the web API — every route that answers JSON says what it answers with a schema of ``api_schemas``,
as in wildintel-uploader and camtrap-verify. The OpenAPI, which says it, is held by test_openapi."""
import importlib
import inspect
import pkgutil
import typing
from unittest.mock import patch

from fastapi import APIRouter
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from pydantic import BaseModel

import wildintel_zooniverse.entrypoints.api as api
from wildintel_zooniverse.shared.answers import Answer
from wildintel_zooniverse.modules.zooniverse.application.use_cases import ZooniverseUseCases
from wildintel_zooniverse.web.main import app


def _routes() -> list[APIRoute]:
    found = []
    for module in pkgutil.iter_modules(api.__path__):
        loaded = importlib.import_module(f"{api.__name__}.{module.name}")
        for router in {id(v): v for v in vars(loaded).values() if isinstance(v, APIRouter)}.values():
            found += [route for route in router.routes if isinstance(route, APIRoute)]
    return found


def _said_by_a_schema(kind) -> bool:
    if isinstance(kind, type) and issubclass(kind, BaseModel):
        return kind.__module__.endswith(".api_schemas")
    args = typing.get_args(kind)
    return typing.get_origin(kind) is list and bool(args) and all(_said_by_a_schema(a) for a in args)


def _not_json(route: APIRoute) -> bool:
    """A file or a stream: what it answers is not a JSON document."""
    return route.response_model is None and "Response" in str(inspect.unwrap(route.endpoint).__annotations__.get("return"))


def test_every_json_route_says_what_it_answers_with_a_schema():
    routes = _routes()
    assert len(routes) > 50
    undeclared = sorted(f"{method} {r.path}" for r in routes if not _not_json(r) and not _said_by_a_schema(r.response_model) for method in r.methods)
    assert not undeclared, f"Routes that answer without a schema of an api_schemas: {undeclared}"


def _models(kind) -> set:
    found = set()
    for arg in typing.get_args(kind):
        found |= _models(arg)
    if isinstance(kind, type) and issubclass(kind, BaseModel) and kind not in found:
        found.add(kind)
        for field in kind.model_fields.values():
            found |= _models(field.annotation)
    return found


def test_every_json_route_answers_with_what_it_leaves_out_left_out():
    """The routes answer with response_model_exclude_unset, so a key an answer leaves out stays out."""
    routes = [r for r in _routes() if not _not_json(r)]
    assert not sorted(f"{r.path}" for r in routes if not r.response_model_exclude_unset)


def test_the_schemas_of_the_answers_are_made_of_answer():
    """An answer holds a key its schema does not say yet as it is (``extra="allow"``), never dropped."""
    models = set().union(*(_models(r.response_model) for r in _routes() if not _not_json(r)))
    assert models and not sorted(m.__name__ for m in models if not issubclass(m, Answer))


def test_only_files_and_streams_answer_without_a_schema():
    streams = {r.path for r in _routes() if _not_json(r)}
    assert streams >= {"/api/upload/start", "/api/settings/log", "/api/backup/download"}
    assert not {"/api/settings", "/api/reports", "/api/zooniverse/projects"} & streams


def test_the_export_of_a_workflow_answers_its_state_but_never_its_download_url():
    client = TestClient(app)
    body = {"username": "bob", "password": "pw", "workflow_id": 7}
    made = {"state": "finished", "pending": False, "updated_at": "2026-03-01T10:00:00Z", "file_date": "2026-03-01T09:00:00Z",
            "url": "https://panoptes-uploads.zooniverse.org/signed?X-Amz-Signature=secret"}
    with patch.object(ZooniverseUseCases, "classifications_export", return_value=made):
        answer = client.post("/api/zooniverse/workflow-export", json=body)
    assert answer.status_code == 200
    assert answer.json() == {"export": {k: made[k] for k in ("state", "pending", "updated_at", "file_date")}}
    assert "secret" not in answer.text

    with patch.object(ZooniverseUseCases, "classifications_export", return_value=None):
        none = client.post("/api/zooniverse/workflow-export", json=body)
    assert none.status_code == 200 and none.json() == {"export": None}


def test_the_version_is_answered():
    answer = TestClient(app).get("/api/version")
    assert answer.status_code == 200 and list(answer.json()) == ["current"] and isinstance(answer.json()["current"], str)
