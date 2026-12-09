# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Shared pytest setup: HOME/XDG_CONFIG_HOME
redirected to a throwaway directory BEFORE anything imports shared.folders — so
the tests never read or write the developer's real settings.toml or
sessions folder."""
import atexit
import os
import shutil
import tempfile
from pathlib import Path


_FAKE_HOME = Path(tempfile.mkdtemp(prefix="wildintel-zooniverse-test-home-"))
os.environ["HOME"] = str(_FAKE_HOME)
os.environ["XDG_CONFIG_HOME"] = str(_FAKE_HOME / ".config")
os.environ["XDG_DOCUMENTS_DIR"] = str(_FAKE_HOME / "Documents")
os.environ["APPDATA"] = str(_FAKE_HOME / "AppData" / "Roaming")
atexit.register(shutil.rmtree, _FAKE_HOME, True)
# TestClient says Host: testserver — a name the app answers only in the tests (see web.access)
os.environ["WILDINTEL_ZOONIVERSE_WEB_ALLOWED_HOSTS"] = '["127.0.0.1", "localhost", "[::1]", "testserver"]'


import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def reports_dir(tmp_path_factory, monkeypatch):
    """Every test with its own reports folder: the runs the endpoints make leave their reports there."""
    from wildintel_zooniverse.shared import folders

    folder = tmp_path_factory.mktemp("reports")
    monkeypatch.setattr(folders, "get_reports_dir", lambda: folder)
    return folder
