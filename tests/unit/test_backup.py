# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Backups of the configs and the reports, through /api/backup."""
import io
import json
import zipfile

import pytest
from fastapi.testclient import TestClient


def _client() -> TestClient:
    from wildintel_zooniverse.web.main import app
    return TestClient(app)


@pytest.fixture(autouse=True)
def settings():
    from wildintel_zooniverse.entrypoints.wiring import config
    from wildintel_zooniverse.entrypoints.wiring.container import settings_service

    config.save_settings(settings_service().from_data({
        "TRAPPER": {"user_name": "alice", "user_password": "s3cret"},
        "ZOONIVERSE": {"user_password": "pw", "export_output_dir": "/here"},
    }))
    yield
    config.save_settings(config.Settings())


def _report(folder) -> str:
    report_id = "20261201-090000_validation"
    (folder / f"{report_id}.json").write_text(json.dumps(
        {"id": report_id, "kind": "validation", "title": "V", "created_at": "2026-12-01T09:00:00+00:00", "entries": []}))
    return report_id


def _zip(files: dict) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zf:
        for name, content in files.items():
            zf.writestr(name, json.dumps(content))
    return buffer.getvalue()


MANIFEST = {"format": "wildintel-zooniverse-backup", "version": 1}


def test_a_backup_holds_no_password_nor_local_folder_and_reports_only_when_asked(reports_dir):
    _report(reports_dir)
    client = _client()
    data = client.get("/api/backup/download").content
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        assert set(zf.namelist()) == {"manifest.json", "configs/default.json"}
        text = zf.read("configs/default.json").decode()
    assert "alice" in text and "s3cret" not in text and "export_output_dir" not in text and "user_password" not in text
    with zipfile.ZipFile(io.BytesIO(client.get("/api/backup/download?reports=true").content)) as zf:
        assert "reports/20261201-090000_validation.json" in zf.namelist()


def test_restoring_adds_what_is_missing_and_replaces_only_when_asked(reports_dir):
    from wildintel_zooniverse.entrypoints.wiring import config

    report_id = _report(reports_dir)
    client = _client()
    data = client.get("/api/backup/download?reports=true").content
    (reports_dir / f"{report_id}.json").unlink()
    settings = config.load_settings()
    settings.TRAPPER.user_name = "bob"
    config.save_settings(settings)

    found = client.post("/api/backup/read", content=data, headers={"Content-Type": "application/zip"}).json()
    assert {(i["kind"], i["here"]) for i in found["items"]} == {("configs", True), ("reports", False)}

    done = client.post("/api/backup/restore", content=data, headers={"Content-Type": "application/zip"}).json()
    assert done["summary"]["reports"]["added"] == 1 and done["summary"]["configs"]["kept"] == 1
    assert config.load_settings().TRAPPER.user_name == "bob"

    client.post("/api/backup/restore?replace=true", content=data, headers={"Content-Type": "application/zip"})
    restored = config.load_settings()
    assert restored.TRAPPER.user_name == "alice"
    assert (restored.TRAPPER.user_password, restored.ZOONIVERSE.export_output_dir) == ("s3cret", "/here")


@pytest.mark.parametrize("data", [
    b"not a zip",
    _zip({"manifest.json": {"format": "other", "version": 1}}),
    _zip({"manifest.json": {**MANIFEST, "version": 2}}),
    _zip({"manifest.json": MANIFEST, "configs/../../x.json": {}}),
    _zip({"manifest.json": MANIFEST, "reports/nope.json": {"id": "nope"}}),
    _zip({"manifest.json": MANIFEST, "configs/a.json": {"TRAPPER": {"download_workers": 0}}}),
])
def test_what_is_not_a_backup_is_refused_and_nothing_written(data):
    from wildintel_zooniverse.entrypoints.wiring import config

    before = [c.id for c in config.list_configs()]
    answer = _client().post("/api/backup/restore", content=data, headers={"Content-Type": "application/zip"})
    assert answer.status_code == 422
    assert [c.id for c in config.list_configs()] == before


def test_what_the_domain_accepts_the_answers_say_too(reports_dir):
    """#175: a manifest of only its format and version, and a report of only its id, kind, title, date and entries,
    are readable, so the schemas of their answers must not ask for more."""
    report = {"id": "20261201-090000_validation", "kind": "validation", "title": "V",
              "created_at": "2026-12-01T09:00:00+00:00", "entries": []}
    data = _zip({"manifest.json": MANIFEST, f"reports/{report['id']}.json": report})
    client = _client()
    headers = {"Content-Type": "application/zip"}
    assert client.post("/api/backup/read", content=data, headers=headers).status_code == 200
    assert client.post("/api/backup/restore", content=data, headers=headers).status_code == 200
    assert client.get("/api/reports").status_code == 200
    assert client.get(f"/api/reports/{report['id']}").status_code == 200


def test_an_answer_leaves_out_what_the_domain_does_not_give(reports_dir):
    """#177: a key the domain does not give is not in the answer — not a ``null`` — so what a client reads is what was kept."""
    report = {"id": "20261201-090000_validation", "kind": "validation", "title": "V",
              "created_at": "2026-12-01T09:00:00+00:00", "entries": []}
    data = _zip({"manifest.json": MANIFEST, f"reports/{report['id']}.json": report})
    client = _client()
    headers = {"Content-Type": "application/zip"}
    assert set(client.post("/api/backup/read", content=data, headers=headers).json()["manifest"]) == {"format", "version"}
    client.post("/api/backup/restore", content=data, headers=headers)
    assert set(client.get(f"/api/reports/{report['id']}").json()) == set(report)
