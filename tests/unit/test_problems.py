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


def test_a_value_the_app_refuses_ends_a_stream_as_an_invalid_request_not_as_a_failure():
    assert problems.of_error(ValueError("No Trapper credentials."))["type"].endswith("#invalid-request")
    assert problems.of_error(RuntimeError("boom"))["type"].endswith("#server-error")


def test_a_stream_that_fails_ends_with_its_problem():
    line = problems.stream_error(RuntimeError("boom"), "boom")
    assert '"type": "error"' in line and "#server-error" in line and line.endswith("\n")


@pytest.mark.parametrize("slug", sorted({k.slug for k in [*problems.KINDS.values(), *problems.OWN_KINDS]}))
def test_each_kind_has_its_entry_in_the_documentation(slug):
    docs = Path(__file__).resolve().parents[2] / "docs" / "errors.md"
    assert f"{{ #{slug} }}" in docs.read_text(encoding="utf-8")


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
