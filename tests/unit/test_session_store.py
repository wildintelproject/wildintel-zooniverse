# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""modules.sessions — the deployment cache (see the Trapper tests for the /api/trapper/upload-preview
integration), and which ids it accepts."""
import pytest
from fastapi.testclient import TestClient

from wildintel_zooniverse.entrypoints.wiring import config
from wildintel_zooniverse.entrypoints.wiring.container import sessions_service
from wildintel_zooniverse.modules.sessions.domain.ports import SessionMissing
from wildintel_zooniverse.modules.sessions.domain.session import new_task_id


def test_deployment_cache_round_trips():
    task_id = new_task_id()
    assert sessions_service().cached_deployment(task_id, 4) is None

    images = [{"media_id": 1, "deployment_id": "D1", "timestamp": "2024-09-04T12:00:00",
              "public": True, "observation_types": ["animal"], "file_url": None, "file_name": "IMG_1.JPG"}]
    sessions_service().cache_deployment(task_id, 4, images)

    assert sessions_service().cached_deployment(task_id, 4) == images
    # A different deployment, or a different session, has no cache of its own.
    assert sessions_service().cached_deployment(task_id, 5) is None
    assert sessions_service().cached_deployment(new_task_id(), 4) is None


def test_writing_the_cache_again_replaces_it():
    task_id = new_task_id()
    sessions_service().cache_deployment(task_id, 4, [{"media_id": 1}])
    sessions_service().cache_deployment(task_id, 4, [{"media_id": 2}])
    assert sessions_service().cached_deployment(task_id, 4) == [{"media_id": 2}]


def test_a_corrupted_cache_file_reads_as_missing():
    task_id = new_task_id()
    sessions_service().cache_deployment(task_id, 4, [{"media_id": 1}])
    (config.get_sessions_dir() / task_id / "trapper_cache" / "4.json").write_text("not json", encoding="utf-8")
    assert sessions_service().cached_deployment(task_id, 4) is None


@pytest.mark.parametrize("task_id", ["..", ".", "../x", "/etc", "", "a/../.."])
def test_an_id_that_is_not_the_apps_never_names_a_folder(task_id):
    config.get_sessions_dir().mkdir(parents=True, exist_ok=True)
    neighbour = config.get_sessions_dir().parent / "keep.txt"
    neighbour.write_text("x", encoding="utf-8")
    sessions = sessions_service()

    sessions.discard(task_id)
    assert sessions.read(task_id) is None
    with pytest.raises(SessionMissing):
        sessions.save_criteria(task_id, {})
    if task_id:  # none is a new session
        with pytest.raises(SessionMissing):
            sessions.save_selection(task_id, task="upload", source_type="trapper", selection={})
    assert neighbour.read_text(encoding="utf-8") == "x"


def test_deleting_the_folder_above_through_the_api_removes_nothing():
    from wildintel_zooniverse.web.main import app

    config.get_sessions_dir().mkdir(parents=True, exist_ok=True)
    neighbour = config.get_sessions_dir().parent / "keep.txt"
    neighbour.write_text("x", encoding="utf-8")
    assert TestClient(app).delete("/api/sessions/%2E%2E").status_code == 200
    assert neighbour.exists()
