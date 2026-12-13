# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
import httpx
import pytest
from fastapi.testclient import TestClient

from wildintel_zooniverse.modules.updates.application.use_cases import UpdateUseCases
from wildintel_zooniverse.modules.updates.domain.ports import ReleaseSource, ReleasesUnavailable
from wildintel_zooniverse.modules.updates.infrastructure.github_releases import GithubReleases


def test_health():
    from wildintel_zooniverse.web.main import app
    assert TestClient(app).get("/api/health").json() == {"status": "ok"}


def _releases(*tags, assets=(), prerelease=()):
    return [
        {"tag_name": tag, "html_url": f"https://github.com/x/releases/{tag}", "draft": False,
         "prerelease": tag in prerelease,
         "assets": [{"name": name, "browser_download_url": f"https://dl/{tag}/{name}"} for name in assets]}
        for tag in tags
    ]


class _Source(ReleaseSource):
    def __init__(self, payload=(), error=None):
        self._payload, self._error = list(payload), error

    def list_releases(self):
        if self._error:
            raise ReleasesUnavailable(self._error)
        return self._payload


def _check(*, current="0.1.0", payload=(), error=None, system="Linux"):
    return UpdateUseCases(_Source(payload, error), app_version=lambda: current, system=lambda: system).check()


def test_check_offers_the_newest_release_ignoring_the_dev_prerelease():
    body = _check(payload=_releases("v0.2.0", "v0.10.0", "dev", "v0.3.0", "v0.11.0", prerelease=("dev", "v0.11.0")))

    assert body["latest"] == "0.10.0" and body["update_available"] is True and body["error"] is None
    assert body["release_url"].endswith("v0.10.0")


def test_check_is_up_to_date_when_nothing_newer_exists():
    body = _check(current="0.3.0", payload=_releases("v0.3.0", "v0.2.0"))

    assert body["latest"] == "0.3.0" and body["update_available"] is False and body["error"] is None


def test_check_download_url_is_the_asset_for_this_os():
    payload = _releases("v0.2.0", assets=["z-0.2.0-linux-x86_64.AppImage", "z-0.2.0-windows-x64.exe"])

    assert _check(payload=payload, system="Windows")["download_url"].endswith("windows-x64.exe")
    assert _check(payload=payload)["download_url"].endswith("linux-x86_64.AppImage")
    assert _check(payload=payload, system="Darwin")["download_url"].endswith("v0.2.0")  # no dmg: release page


def test_check_reports_an_error_instead_of_pretending_to_be_up_to_date():
    body = _check(error="offline")

    assert body["update_available"] is False and "offline" in body["error"]


def test_check_skips_the_request_in_a_development_build():
    body = _check(current="dev", error="must not be called")

    assert body["error"] is None and body["update_available"] is False


def test_github_releases_reads_the_list_and_names_what_went_wrong():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["query"] = request.url.query
        return httpx.Response(200, json=_releases("v0.2.0"))

    source = GithubReleases(httpx.Client(transport=httpx.MockTransport(handler)))
    assert [r["tag_name"] for r in source.list_releases()] == ["v0.2.0"] and b"per_page=30" in seen["query"]

    down = GithubReleases(httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(403))))
    with pytest.raises(ReleasesUnavailable, match="403"):
        down.list_releases()


def test_github_releases_does_not_hide_a_bug_as_an_unavailable_service():
    bad_body = GithubReleases(httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, content=b"<html>"))))
    with pytest.raises(ReleasesUnavailable):  # a body that is not JSON
        bad_body.list_releases()

    class Broken(httpx.Client):
        def get(self, *args, **kwargs):
            raise KeyError("a bug")

    with pytest.raises(KeyError):
        GithubReleases(Broken()).list_releases()


def test_the_endpoint_answers_what_the_use_case_says():
    from dishka import Provider, Scope, make_container
    from dishka.integrations.fastapi import setup_dishka
    from fastapi import FastAPI

    from wildintel_zooniverse.entrypoints.api import health
    from wildintel_zooniverse.modules.updates.domain.ports import UpdatesService

    use_cases = UpdateUseCases(_Source(_releases("v99.0.0")), app_version=lambda: "0.1.0", system=lambda: "Linux")
    provider = Provider(scope=Scope.APP)
    provider.provide(lambda: use_cases, provides=UpdatesService)
    app = FastAPI()
    app.include_router(health.router)
    setup_dishka(make_container(provider), app)

    body = TestClient(app).get("/api/version/check").json()
    assert body["latest"] == "99.0.0" and body["update_available"] is True
