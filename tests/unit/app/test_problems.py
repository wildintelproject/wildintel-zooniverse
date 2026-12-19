# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Every error of the API is a problem detail (RFC 9457), and each kind is told in docs/errors.md."""
from pathlib import Path

import re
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


def test_a_value_the_app_refuses_ends_a_stream_as_an_invalid_request_not_as_a_failure():
    assert problems.of_error(ValueError("No Trapper credentials."))["type"].endswith("#invalid-request")
    assert problems.of_error(RuntimeError("boom"))["type"].endswith("#server-error")


def test_a_stream_that_fails_ends_with_its_problem():
    line = problems.stream_error(RuntimeError("boom"), "boom")
    assert '"type": "error"' in line and "#server-error" in line and line.endswith("\n")


def test_every_kind_has_its_entry_in_the_documentation_and_no_entry_is_without_a_kind():
    docs = Path(__file__).resolve().parents[3] / "docs" / "errors.md"
    told = set(re.findall(r"^### `([a-z0-9-]+)`", docs.read_text(encoding="utf-8"), re.M))
    kinds = {k.slug for k in [*problems.KINDS.values(), *problems.OWN_KINDS]}
    assert kinds - told == set(), "kinds not in docs/errors.md"
    assert told - kinds == set(), "docs/errors.md tells kinds that are not"


def test_each_kind_that_a_class_raises_says_which_in_the_documentation():
    docs = (Path(__file__).resolve().parents[3] / "docs" / "errors.md").read_text(encoding="utf-8")
    for cls, kind in problems.KINDS.items():
        entry = docs.split(f"### `{kind.slug}`", 1)[1].split("\n### ", 1)[0]
        assert f"Raised as `{cls.__name__}`." in entry, kind.slug


def test_the_settings_that_cannot_be_are_a_422_with_their_fields():
    from wildintel_zooniverse.entrypoints.wiring.container import settings_service
    from wildintel_zooniverse.modules.settings.domain.rules import InvalidSettings

    def broken():
        raise InvalidSettings([{"loc": ("ZOONIVERSE", "upload_workers"), "msg": "too many"}])

    service = settings_service()
    original, service.load = service.load, broken
    try:
        answer = _client().get("/api/settings")
    finally:
        service.load = original
    body = answer.json()
    assert answer.status_code == 422 and body["type"].endswith("#invalid-settings")
    assert body["errors"][0]["msg"] == "too many" and "upload_workers" in body["detail"]


def test_a_missing_session_is_of_its_kind():
    answer = _client().post("/api/upload/dry-run", json={"task_id": "nope", "trapper": {}, "zooniverse": {}})
    assert answer.status_code in (404, 422)
    if answer.status_code == 404:
        assert answer.json()["type"].endswith("#session-missing")


# Errors that never reach a person: the use case that asks catches them and says it in its own words.
CAUGHT_INSIDE = {"ReleasesUnavailable"}


def test_every_error_of_the_domains_has_its_kind():
    """A new error of a module is told in the documentation too: add it (or its base) to problems.KINDS."""
    import importlib
    import pkgutil

    import wildintel_zooniverse.modules as modules

    missing = []
    for info in pkgutil.walk_packages(modules.__path__, "wildintel_zooniverse.modules."):
        if ".domain" not in info.name:
            continue
        module = importlib.import_module(info.name)
        for cls in vars(module).values():
            if (isinstance(cls, type) and issubclass(cls, Exception) and cls.__module__ == info.name
                    and cls.__name__ not in CAUGHT_INSIDE and not set(cls.__mro__) & set(problems.KINDS)):
                missing.append(f"{info.name}:{cls.__name__}")
    assert not missing, missing


def test_a_bug_is_a_500_that_shows_none_of_its_text(monkeypatch):
    """A TypeError inside a call to a service is not hidden as a 400 with its words: it is the unforeseen."""
    from wildintel_zooniverse.entrypoints.api import trapper as router
    from wildintel_zooniverse.entrypoints.wiring.container import app_container
    from wildintel_zooniverse.modules.trapper.domain.ports import TrapperService

    service = app_container().get(TrapperService)
    monkeypatch.setattr(service, "test_connection", lambda *a, **k: (_ for _ in ()).throw(TypeError("internal detail")))
    monkeypatch.setattr(router, "resolve_trapper", lambda trapper, req: ("https://t.example.org", "u", "p"))
    answer = TestClient(__import__("wildintel_zooniverse.web.main", fromlist=["app"]).app, raise_server_exceptions=False).post(
        "/api/trapper/test-connection", json={"url": "https://t.example.org", "username": "u", "password": "p"})
    body = answer.json()
    assert answer.status_code == 500 and body["type"].endswith("#server-error")
    assert "internal detail" not in answer.text


def test_what_is_foreseen_keeps_its_words():
    from wildintel_zooniverse.entrypoints.error_messages import status_and_words

    assert status_and_words(ValueError("Choose a destination.")) == (400, "Choose a destination.")
    assert status_and_words(KeyError("x"))[0] == 500 and "x" not in status_and_words(KeyError("x"))[1]


def test_the_settings_that_cannot_be_are_a_422_with_their_fields_wherever_they_are_met():
    from wildintel_zooniverse.entrypoints.api.errors import http_error
    from wildintel_zooniverse.modules.settings.domain.rules import InvalidSettings

    answer = http_error(InvalidSettings([{"loc": ("GENERAL", "log_level"), "msg": "not a level"}]))
    assert answer.status_code == 422
    assert answer.detail["errors"][0]["msg"] == "not a level" and "log_level" in answer.detail["message"]  # type: ignore[index]


def test_a_bug_reading_a_run_is_not_a_missing_session(monkeypatch):
    from wildintel_zooniverse.entrypoints.wiring.container import app_container
    from wildintel_zooniverse.modules.upload.domain.ports import UploadService
    from wildintel_zooniverse.web.main import app

    service = app_container().get(UploadService)
    monkeypatch.setattr(service, "load_run", lambda task_id: (_ for _ in ()).throw(KeyError("destination")))
    answer = TestClient(app, raise_server_exceptions=False).post(
        "/api/upload/dry-run", json={"task_id": "t", "trapper": {}, "zooniverse": {}})
    assert answer.status_code in (422, 500) and answer.status_code != 404


def test_only_what_is_foreseen_is_warned_of_by_the_routers(caplog):
    import logging

    from wildintel_zooniverse.entrypoints.api.errors import log_foreseen

    log = logging.getLogger("test.routers")
    with caplog.at_level(logging.WARNING, logger="test.routers"):
        log_foreseen(log, "failed: %s", ValueError("a value"))
        log_foreseen(log, "failed: %s", TypeError("a bug"))
    assert [r.getMessage() for r in caplog.records] == ["failed: a value"]


def test_a_bug_at_the_start_of_a_call_goes_up_to_the_unforeseen_handler():
    import logging

    from wildintel_zooniverse.entrypoints.api.errors import refusal

    log = logging.getLogger("test.start")
    assert refusal(log, "failed: %s", ValueError("a value")).status_code == 400
    with pytest.raises(TypeError):
        refusal(log, "failed: %s", TypeError("a bug"))


def test_the_command_line_does_not_tell_to_set_a_value_when_the_settings_file_is_wrong(monkeypatch):
    import click

    from wildintel_zooniverse.entrypoints.cli import common
    from wildintel_zooniverse.modules.settings.domain.rules import InvalidSettings

    class Broken:
        def resolve_credentials(self, *args):
            raise InvalidSettings([{"loc": ("settings.toml",), "msg": "invalid TOML"}])

    monkeypatch.setattr(common, "trapper_api", lambda: Broken())
    shown = []
    monkeypatch.setattr(common, "fail", lambda message, code=1: (shown.append(message), click.exceptions.Exit(code))[1])
    with pytest.raises(click.exceptions.Exit):
        common.trapper_credentials()
    assert shown == ["settings.toml: invalid TOML"]


# ── #171: what was sent is never said, and the OpenAPI says the media type the API answers ──────────────────────────────

def _body_app():
    from fastapi import FastAPI
    from pydantic import BaseModel

    class Body(BaseModel):
        name: str
        count: int

    app = FastAPI(responses=problems.RESPONSES)
    problems.install(app)

    @app.post("/body")
    def body(b: Body) -> dict:
        return {}

    return app


def test_the_fields_that_are_wrong_never_say_what_was_sent():
    answer = TestClient(_body_app(), raise_server_exceptions=False).post("/body", json={"count": "many", "secret": "hunter2"})
    found = answer.json()
    assert answer.status_code == 422 and "hunter2" not in answer.text
    assert all(set(e) == {"type", "loc", "msg"} for e in found["errors"])
    assert [e["loc"] for e in found["errors"]] == [["body", "name"], ["body", "count"]]


def test_a_body_with_a_number_json_cannot_hold_is_still_an_invalid_request_and_not_a_500():
    answer = TestClient(_body_app(), raise_server_exceptions=False).post(
        "/body", content='{"name": NaN, "count": 1}', headers={"content-type": "application/json"})
    found = answer.json()
    assert answer.status_code == 422 and found["type"].endswith("#invalid-request") and found["errors"][0]["loc"] == ["body", "name"]


def test_the_settings_that_cannot_be_never_say_what_was_typed(tmp_path):
    from wildintel_zooniverse.modules.settings.domain.rules import InvalidSettings
    from wildintel_zooniverse.modules.settings.infrastructure.toml_files import TomlSettingsFiles
    with pytest.raises(InvalidSettings) as caught:
        TomlSettingsFiles(default_file=tmp_path / "settings.toml", configs_dir=tmp_path / "configs", pointer=tmp_path / "active").from_data({"ZOONIVERSE": {"upload_workers": "hunter2"}})
    assert caught.value.errors and all("input" not in e for e in caught.value.errors) and "hunter2" not in str(caught.value)


def test_the_answer_for_settings_that_cannot_be_says_where_and_what_and_nothing_else():
    from wildintel_zooniverse.entrypoints.wiring.container import settings_service
    from wildintel_zooniverse.modules.settings.domain.rules import InvalidSettings

    def broken():
        raise InvalidSettings([{"type": "int_parsing", "loc": ("ZOONIVERSE", "upload_workers"), "msg": "too many", "input": "hunter2"}])

    service = settings_service()
    original, service.load = service.load, broken
    try:
        answer = _client().get("/api/settings")
    finally:
        service.load = original
    assert answer.status_code == 422 and "hunter2" not in answer.text
    assert answer.json()["errors"] == [{"type": "int_parsing", "loc": ["ZOONIVERSE", "upload_workers"], "msg": "too many"}]


def test_the_settings_that_cannot_be_say_the_same_wherever_they_are_met(monkeypatch):
    # the routes that load the settings (a trapper or a zooniverse call…) answer through ``http_error``, not through the handler of ``InvalidSettings``
    from wildintel_zooniverse.entrypoints.wiring.container import settings_service
    from wildintel_zooniverse.modules.settings.domain.rules import InvalidSettings

    def broken(*args, **kwargs):
        raise InvalidSettings([{"type": "int_parsing", "loc": ("ZOONIVERSE", "upload_workers"), "msg": "too many", "input": float("nan"), "ctx": {"p": "hunter2"}},
                               {"loc": ("settings.toml",), "msg": "invalid TOML", "input": "hunter2"}])

    monkeypatch.setattr(settings_service(), "load", broken)
    from wildintel_zooniverse.web.main import app
    answer = TestClient(app, raise_server_exceptions=False).post("/api/trapper/test-connection?save=false", json={})    # no credentials: the saved ones are read
    body = answer.json()
    assert answer.status_code == 422 and body["type"].endswith("#invalid-settings") and "hunter2" not in answer.text
    assert body["errors"] == [{"type": "int_parsing", "loc": ["ZOONIVERSE", "upload_workers"], "msg": "too many"},
                              {"type": "", "loc": ["settings.toml"], "msg": "invalid TOML"}]    # every one says type, loc and msg


def test_the_openapi_says_the_media_type_the_api_answers_and_the_fields_of_a_request_that_is_not_valid():
    from wildintel_zooniverse.web.main import app
    api = app.openapi()
    assert {"Problem", "FieldProblem"} <= set(api["components"]["schemas"])
    assert "errors" in api["components"]["schemas"]["Problem"]["properties"]
    assert set(api["components"]["schemas"]["FieldProblem"]["properties"]) == {"type", "loc", "msg"}
    for path, ops in api["paths"].items():
        for method, operation in ops.items():
            if not isinstance(operation, dict):                              # a path item may hold more than operations
                continue
            for status in ("4XX", "422", "5XX"):
                if status not in operation["responses"]:
                    continue
                content = operation["responses"][status]["content"]
                assert list(content) == ["application/problem+json"], f"{method.upper()} {path} {status}"
                assert content["application/problem+json"]["schema"]["$ref"].endswith("/Problem")


def test_the_openapi_is_made_again_when_the_routes_change_and_when_it_was_made_before_install():
    from fastapi import FastAPI
    app = FastAPI(responses=problems.RESPONSES)
    before = app.openapi()                                                  # made before install and cached by FastAPI
    problems.install(app)

    @app.get("/a")
    def a() -> dict:
        return {}

    assert "/a" in app.openapi()["paths"]                                   # the routes that came after
    responses = app.openapi()["paths"]["/a"]["get"]["responses"]
    assert list(responses["422"]["content"]) == ["application/problem+json"] and before is not app.openapi()

    @app.get("/b")
    def b() -> dict:
        return {}

    assert {"/a", "/b"} <= set(app.openapi()["paths"])                      # a route added after the first OpenAPI is there too


def test_the_media_type_is_moved_only_where_the_problem_is_said_and_whatever_a_path_holds_is_left():
    import copy
    ref = {"schema": {"$ref": "#/components/schemas/Problem"}}
    schema = {"paths": {"/x": {"parameters": [{"name": "id", "in": "query"}], "summary": "x",
                               "get": {"responses": {"200": {"content": {"application/json": {"schema": {"$ref": "#/components/schemas/Other"}}}},
                                                     "404": {"description": "no content"},
                                                     "422": {"content": {"application/json": ref}},
                                                     "409": {"content": {"application/json": ref, "application/problem+json": {"schema": {"type": "object"}}}}}}}}}
    done = problems._as_problem_media(schema)["paths"]["/x"]["get"]["responses"]
    assert list(done["200"]["content"]) == ["application/json"]             # an answer that is not a problem
    assert "content" not in done["404"] and list(done["422"]["content"]) == ["application/problem+json"]
    assert done["409"]["content"] == {"application/problem+json": {"schema": {"type": "object"}}}      # what the route says of its own is kept
    assert problems._as_problem_media({"paths": {"/y": {"get": {"responses": {"200": {"content": None}}}}}})        # a null content is left alone
    assert problems._as_problem_media(copy.deepcopy(schema)) == schema      # again: nothing changes


def test_the_title_of_a_status_that_http_has_no_name_for_is_error_and_does_not_fail():
    assert problems.problem(499, detail="Closed.")["title"] == "Error"


def test_an_answer_that_has_no_body_has_none():
    from fastapi import FastAPI, HTTPException
    app = FastAPI()
    problems.install(app)

    @app.get("/same")
    def same() -> dict:
        raise HTTPException(304)

    answer = TestClient(app).get("/same")
    assert answer.status_code == 304 and answer.content == b""
