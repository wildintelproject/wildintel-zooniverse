# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Camtrap DP packages as a source: reading them, and uploading from them. Frictionless (which fetches the schemas) and
Zooniverse are faked: no network."""
import gzip
import io
import json
import zipfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import httpx
import pytest
from fastapi.testclient import TestClient

from wildintel_zooniverse.entrypoints.wiring.container import camtrap_api, sessions_service, zooniverse_api
from wildintel_zooniverse.modules.camtrapdp.application.use_cases import CamtrapUseCases
from wildintel_zooniverse.modules.camtrapdp.domain.package import CamtrapError, CamtrapSelection
from wildintel_zooniverse.modules.camtrapdp.infrastructure.packages import DiskPackages
from wildintel_zooniverse.modules.sessions.domain.session import new_task_id
from wildintel_zooniverse.modules.trapper.domain.sampling import Candidate
from wildintel_zooniverse.modules.trapper.domain.selection import UploadCriteria
from wildintel_zooniverse.modules.upload.application import pipeline as pipeline_module
from wildintel_zooniverse.modules.upload.infrastructure.zooniverse_transfer import ZooniverseTransfer
from wildintel_zooniverse.modules.zooniverse.domain.subjects import media_id_of

MEDIA_COLUMNS = "mediaID,deploymentID,timestamp,filePath,filePublic,fileMediatype,fileName"
MEDIA = [
    "1001,d1,2026-01-15T06:00:00+00:00,images/a.jpg,true,image/jpeg,a.jpg",
    "m-private,d1,2026-01-15T07:00:00+00:00,images/b.jpg,false,image/jpeg,b.jpg",
    "m-human,d1,2026-01-15T08:00:00+00:00,images/c.jpg,true,image/jpeg,c.jpg",
    "m-last,d1,2026-01-15T09:00:00+00:00,images/d.jpg,true,image/jpeg,d.jpg",
    "m-remote,d2,2026-01-15T09:00:00+00:00,https://example.org/e.jpg,true,image/jpeg,e.jpg",
    "m-video,d2,2026-01-15T09:00:00+00:00,images/v.mp4,true,video/mp4,v.mp4",
]
# the human is only said by an event, not on the image itself
OBSERVATIONS = [
    "deploymentID,mediaID,observationType,eventStart,eventEnd",
    "d1,1001,animal,,",
    "d1,,human,2026-01-15T07:59:00+00:00,2026-01-15T08:01:00+00:00",
]


def _package(folder: Path, media=MEDIA, *, gzipped=False) -> Path:
    (folder / "images").mkdir(parents=True)
    for name in "abcd":
        (folder / "images" / f"{name}.jpg").write_bytes(f"jpeg {name}".encode())
    resources = [{"name": n, "path": f"{n}.csv"} for n in ("deployments", "media", "observations")]
    (folder / "datapackage.json").write_text(json.dumps({
        "title": "Doñana test", "resources": resources, "licenses": [{"scope": "media", "name": "CC-BY-4.0"}],
    }), encoding="utf-8")
    tables = {"deployments": ["deploymentID", "d1", "d2"], "media": [MEDIA_COLUMNS, *media], "observations": OBSERVATIONS}
    for name, lines in tables.items():
        content = ("\n".join(lines) + "\n").encode()
        if gzipped:
            (folder / f"{name}.csv.gz").write_bytes(gzip.compress(content))
        else:
            (folder / f"{name}.csv").write_bytes(content)
    return folder


def _packages(tmp_path, errors=(), **kwargs) -> DiskPackages:
    return DiskPackages(lambda: tmp_path / "cache", validate=lambda datapackage: list(errors), **kwargs)


@pytest.fixture
def packages(tmp_path):
    """The app's own packages, without frictionless."""
    kept = camtrap_api()._packages
    with patch.object(kept, "_validate", lambda datapackage: []):
        yield kept


def _client() -> TestClient:
    from wildintel_zooniverse.web.main import app
    return TestClient(app)


def _selection(folder, **extra):
    return {"source": "folder", "location": str(folder), "title": "Doñana test", "deployments": ["d1", "d2"],
            "include_private": False, **extra}


def test_inspecting_says_what_each_deployment_holds(tmp_path, packages):
    folder = _package(tmp_path / "pkg")
    response = _client().post("/api/camtrapdp/inspect", json={"source": "folder", "location": str(folder)})

    assert response.status_code == 200, response.text
    assert response.json() == {
        "source": "folder", "location": str(folder), "title": "Doñana test", "media_license": "CC-BY-4.0",
        "deployments": [{"deployment_id": "d1", "images": 4, "private": 1, "missing": 0},
                        {"deployment_id": "d2", "images": 1, "private": 0, "missing": 0}],
        "other_media": 1,
    }


def test_an_invalid_package_says_why_and_the_original_is_left_alone(tmp_path):
    folder = _package(tmp_path / "pkg", gzipped=True)
    before = sorted((p.name, p.read_bytes()) for p in folder.iterdir() if p.is_file())
    seen = []

    def validate(datapackage):
        seen.append(sorted(p.name for p in datapackage.parent.iterdir()))
        return ["media: wrong timestamp"]

    with pytest.raises(CamtrapError, match="wrong timestamp"):
        DiskPackages(lambda: tmp_path / "cache", validate=validate).check("folder", str(folder))

    assert seen == [["datapackage.json", "deployments.csv", "media.csv", "observations.csv"]]  # an unpacked copy
    assert sorted((p.name, p.read_bytes()) for p in folder.iterdir() if p.is_file()) == before


@pytest.mark.parametrize("path", ["../secret.jpg", "/etc/passwd", "images/../../secret.jpg", "file:///etc/passwd", "images/link.jpg", ".", ""])
def test_nothing_is_read_from_outside_the_package(tmp_path, path):
    folder = _package(tmp_path / "pkg")
    (tmp_path / "secret.jpg").write_bytes(b"private")
    (folder / "images" / "link.jpg").symlink_to(tmp_path / "secret.jpg")
    packages = _packages(tmp_path)

    assert packages.locate(packages.read("folder", str(folder)), path) is None


def test_only_public_images_unless_asked_and_events_count_for_the_human_filter(tmp_path, packages):
    folder = _package(tmp_path / "pkg")
    criteria = UploadCriteria(max_interval=60, only_classified=False, remove_middle_humans=True)

    def chosen(include_private):
        selection = CamtrapSelection("folder", str(folder), "t", ["d1"], include_private)
        return [c.media_id for c in next(camtrap_api().selections_stream(selection, criteria)).selected]

    # each image is a sequence of its own: the middle one with a human (said by an event) is left out
    assert chosen(False) == ["1001", "m-last"]
    assert chosen(True) == ["1001", "m-private", "m-last"]


def test_a_zip_at_an_address_is_downloaded_once_and_again_when_inspected(tmp_path):
    folder = _package(tmp_path / "pkg")
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as zf:
        for f in folder.rglob("*"):
            if f.is_file():
                zf.write(f, Path("inner") / f.relative_to(folder))
    asked = []

    def serve(request):
        asked.append(str(request.url))
        return httpx.Response(200, content=archive.getvalue())

    packages = _packages(tmp_path, http=lambda: httpx.Client(transport=httpx.MockTransport(serve)))
    url = "https://example.org/pkg.zip"

    assert len(packages.read("url", url).media) == 6
    packages.read("url", url)
    assert len(asked) == 1
    packages.check("url", url)
    assert len(asked) == 2


@pytest.mark.parametrize(("location", "words"), [("ftp://example.org/p.zip", "http"), ("https://example.org/no.zip", "not a zip")])
def test_a_wrong_address_is_refused(tmp_path, location, words):
    packages = _packages(tmp_path, http=lambda: httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, content=b"x"))))
    with pytest.raises(CamtrapError, match=words):
        packages.read("url", location)


def test_only_a_package_s_upload_reads_files_of_this_computer(tmp_path):
    (tmp_path / "a.jpg").write_bytes(b"jpeg")
    image = Candidate("1", "d1", None, True, file_url=str(tmp_path / "a.jpg"))

    with pytest.raises(ValueError, match="no file URL"):
        ZooniverseTransfer(MagicMock(), ("u", "p"), 1, 2).download(image, tmp_path / "out.jpg")
    ZooniverseTransfer(MagicMock(), ("u", "p"), 1, 2, local_files=True).download(image, tmp_path / "out.jpg")
    assert (tmp_path / "out.jpg").read_bytes() == b"jpeg"


def test_uploading_a_package_needs_no_trapper_and_its_ids_are_not_taken_for_trapper_s(tmp_path, packages, monkeypatch):
    monkeypatch.setattr(pipeline_module, "DRY_RUN_STEP_DELAY", 0)
    folder = _package(tmp_path / "pkg", MEDIA[:2])
    created = []

    def create_subject(client, project_id, subject_set_id, path, metadata):
        created.append((path.name, path.read_bytes(), dict(metadata)))
        return "91"

    monkeypatch.setattr(zooniverse_api(), "get_or_create_subject_set", lambda *a: (8, False))
    monkeypatch.setattr(zooniverse_api(), "new_client", lambda *a: MagicMock())
    monkeypatch.setattr(zooniverse_api(), "create_subject", create_subject)
    task_id = new_task_id()
    client = _client()
    saved = client.post("/api/sessions/selection", json={
        "task_id": None, "source_type": "camtrapdp", "selection": _selection(folder, deployments=["d1"])})
    assert saved.status_code == 200, saved.text
    task_id = saved.json()["task_id"]
    sessions_service().save_destination(task_id, {"project": {"id": 5, "name": "P", "slug": "o/p"}, "subject_set_name": "S"})
    body = {"task_id": task_id, "trapper": {}, "zooniverse": {"username": "bob", "password": "pw"}}

    lines = [line for line in map(json.loads, client.post("/api/upload/start", json=body).text.splitlines()) if line["type"] != "report"]

    assert lines[-1] == {"type": "done", "dry_run": False, "uploaded": 1, "skipped": 0, "failed": 0, "filtered_out": 0}
    [(name, content, metadata)] = created
    assert (name, content) == ("1001__a.jpg", b"jpeg a")
    assert metadata == {"image_name": name, "Filename": name, "#mediaID": "1001", "#deploymentID": "d1", "license": "CC-BY-4.0"}
    assert media_id_of(metadata) is None  # 1001 is not Trapper's media 1001
    assert sessions_service().uploaded(task_id) == {"1001"}

    again = [line for line in map(json.loads, client.post("/api/upload/start", json=body).text.splitlines()) if line["type"] != "report"]
    assert again[-1]["skipped"] == 1 and len(created) == 1


@pytest.mark.parametrize("source_type", ["trapper", "camtrapdp"])
def test_a_selection_must_be_of_its_source(tmp_path, source_type):
    selection = _selection(tmp_path) if source_type == "trapper" else {
        "url": "https://t/", "research_project": {"pk": 1, "name": "r"}, "classification_project": {"pk": 1, "name": "c"},
        "collection": {"pk": 1, "name": "c"}, "deployments": [{"pk": 1, "deployment_id": "d"}], "all_deployments": True}
    response = _client().post("/api/sessions/selection", json={"source_type": source_type, "selection": selection})
    assert response.status_code == 422


def test_the_preview_gives_the_same_lines_as_trapper_s(tmp_path, packages):
    folder = _package(tmp_path / "pkg")
    body = {"selection": _selection(folder), "criteria": {"max_interval": 60}, "detail": False}
    lines = [json.loads(line) for line in _client().post("/api/camtrapdp/preview", json=body).text.splitlines()]

    assert [line["type"] for line in lines] == ["deployment", "deployment", "done"]
    assert lines[0]["images"] == 4 and lines[0]["candidates"] == 3


def test_an_address_in_capitals_is_downloaded_not_read_from_disk(tmp_path):
    image = Candidate("1", "d1", None, True, file_url="HTTP://example.org/../../secret.jpg")
    transfer = ZooniverseTransfer(MagicMock(), ("u", "p"), 1, 2, local_files=True)
    with patch("shutil.copyfile") as copy, patch.object(httpx, "stream", side_effect=httpx.ConnectError("no")), \
            patch.object(httpx.Client, "stream", side_effect=httpx.ConnectError("no")), pytest.raises(httpx.ConnectError):
        transfer.download(image, tmp_path / "out.jpg")
    copy.assert_not_called()


EXAMPLES = Path(__file__).resolve().parents[2] / "examples" / "camtrapdp"
# (images, not public, files missing) of each deployment, and the media that are not images
EXAMPLE_COUNTS = {
    "basic": ([(3, 1, 0), (2, 0, 0)], 0),
    "sequences": ([(20, 0, 0)], 0),
    "all-private": ([(4, 4, 0)], 0),
    "missing-image": ([(3, 0, 1)], 0),
    "gzipped-tables": ([(3, 0, 0), (3, 0, 0)], 0),
    "with-video": ([(3, 0, 0)], 1),
}


@pytest.mark.parametrize("name", EXAMPLE_COUNTS)
@pytest.mark.parametrize("zipped", [False, True])
def test_the_examples_are_read_as_folders_and_as_zips(tmp_path, name, zipped):
    packages = _packages(tmp_path, http=lambda: httpx.Client(transport=httpx.MockTransport(
        lambda request: httpx.Response(200, content=(EXAMPLES / "zips" / f"{name}.zip").read_bytes()))))
    service = CamtrapUseCases(packages)

    summary = service.inspect("url", "https://example.org/p.zip") if zipped else service.inspect("folder", str(EXAMPLES / name))

    counts, other = EXAMPLE_COUNTS[name]
    assert [(d["images"], d["private"], d["missing"]) for d in summary["deployments"]] == counts
    assert summary["other_media"] == other
