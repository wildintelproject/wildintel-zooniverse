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

from fastapi import APIRouter, FastAPI
from fastapi.exceptions import ResponseValidationError
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from pydantic import BaseModel

import wildintel_zooniverse.entrypoints.api as api
from wildintel_zooniverse.shared.answers import Answer, ExactAnswer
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
    assert not sorted(f"{method} {r.path}" for r in routes if not r.response_model_exclude_unset for method in r.methods)


# The modules whose answers the app builds itself (#201): their schemas are exact. ``sessions`` and ``reports`` read manifests and reports that
# another version may have written, and ``backup`` the manifest of a zip: they stay an ``Answer``, because a key more there must not turn an
# answer into a 500 (that is what wildintel-zooniverse #175 was). A module joins this tuple when it is looked at.
EXACT_MODULES = ("camtrapdp", "classifications", "entrypoints", "settings", "trapper", "updates", "zooniverse")


def _module_of(model: type) -> str:
    """The module of a schema: the name of its folder in ``modules``, or ``entrypoints`` for the answers shared by the routes."""
    if model.__module__.startswith("wildintel_zooniverse.modules."):
        return model.__module__.split(".")[2]
    return "entrypoints" if model.__module__.startswith("wildintel_zooniverse.entrypoints.") else ""


def _answer_models() -> set:
    models = set().union(*(_models(r.response_model) for r in _routes() if not _not_json(r)))
    assert models
    return models


def test_the_schemas_of_the_answers_are_made_of_answer_and_hold_what_they_do_not_say():
    """An answer holds a key its schema does not say yet as it is (``extra="allow"``), never dropped: every schema is an ``Answer`` and none
    changes that — but those of the exact modules, which refuse it."""
    models = _answer_models()
    assert not sorted(m.__name__ for m in models if not issubclass(m, Answer))
    loose = [m for m in models if _module_of(m) not in EXACT_MODULES]
    assert not sorted(m.__name__ for m in loose if m.model_config.get("extra") != "allow")


def test_the_schemas_of_the_exact_modules_are_exact_and_the_others_are_not():
    """#201: a schema of a module in ``EXACT_MODULES`` is an ``ExactAnswer`` (it refuses a key it does not say), and one that is not in them is
    not, so a module is made exact on purpose and the list says which."""
    models = _answer_models()
    exact = {m for m in models if _module_of(m) in EXACT_MODULES}
    assert exact
    assert not sorted(m.__name__ for m in exact if not issubclass(m, ExactAnswer) or m.model_config.get("extra") != "forbid")
    assert not sorted(m.__name__ for m in models - exact if issubclass(m, ExactAnswer))
    assert {_module_of(m) for m in exact} == set(EXACT_MODULES)


def test_a_key_that_an_exact_answer_does_not_say_is_refused_and_one_it_leaves_out_stays_out():
    class Told(ExactAnswer):
        said: int
        sometimes: typing.Optional[str] = None

    told_app = FastAPI()

    @told_app.get("/told", response_model=Told, response_model_exclude_unset=True)
    def told() -> dict:
        return {"said": 1}

    @told_app.get("/more", response_model=Told, response_model_exclude_unset=True)
    def more() -> dict:
        return {"said": 1, "unsaid": "refused"}

    @told_app.get("/less", response_model=Told, response_model_exclude_unset=True)
    def less() -> dict:
        return {"sometimes": "x"}

    client = TestClient(told_app)
    assert client.get("/told").json() == {"said": 1}
    for path in ("/more", "/less"):
        try:
            client.get(path)
        except ResponseValidationError:
            continue
        raise AssertionError(f"{path} should have been refused")


def test_a_key_an_answer_holds_that_its_schema_does_not_say_is_passed_on_and_one_it_leaves_out_stays_out():
    class Shown(Answer):
        said: int
        sometimes: typing.Optional[str] = None

    api = FastAPI()

    @api.get("/shown", response_model=Shown, response_model_exclude_unset=True)
    def shown() -> dict:
        return {"said": 1, "unsaid": "kept"}

    assert TestClient(api).get("/shown").json() == {"said": 1, "unsaid": "kept"}


def test_every_route_of_the_app_is_one_of_the_routes_this_file_checks():
    """``_routes()`` finds the routes of the modules of ``entrypoints.api``: a route added to the app anywhere else would escape every test of it."""
    operations = {(method.upper(), path) for path, item in app.openapi()["paths"].items() for method in item}
    found = {(method, r.path_format) for r in _routes() for method in r.methods if method != "HEAD"}
    assert operations == found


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


def test_what_the_domain_enumerates_is_a_literal_of_the_schema_so_the_frontend_can_check_it():
    """#195: the kind of what a backup holds and the summary of a restoration are said by the schema (the OpenAPI says them as an `enum` and as one
    key for each kind), and `api.contract.ts` compares them with `types.ts`. What is read from a file on disk (the phase of a session, the kind and
    the status of a report) stays a `str`, so that an unknown one does not turn a list into a 500."""
    schemas = TestClient(app).get("/openapi.json").json()["components"]["schemas"]
    assert schemas["BackupItemAnswer"]["properties"]["kind"]["enum"] == ["configs", "reports"]
    assert set(schemas["RestoreSummaryAnswer"]["properties"]) == {"configs", "reports"}
    assert set(schemas["RestoreSummaryAnswer"]["required"]) == {"configs", "reports"}
    assert schemas["MediaListsAnswer"]["required"] == ["include", "exclude"]
    for schema, key in (("ManifestAnswer", "phase"), ("ManifestAnswer", "task"), ("ManifestAnswer", "source_type"), ("ReportSummaryAnswer", "kind"), ("ReportSummaryAnswer", "status")):
        assert "enum" not in schemas[schema]["properties"][key], (schema, key)


def test_every_route_is_a_plain_def():
    """A route that is ``async`` cannot be injected by the synchronous container of Dishka: the routes are ``def`` with ``FromDishka``, as in
    wildintel-uploader and camtrap-verify."""
    routes = _routes()
    assert routes
    assert sorted(f"{method} {r.path}" for r in routes if inspect.iscoroutinefunction(inspect.unwrap(r.endpoint)) for method in r.methods) == []
