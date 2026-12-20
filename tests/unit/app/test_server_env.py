# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""#205: the packaged app reads the ``.env`` beside its executable, as camtrap-verify."""
from pathlib import Path

from wildintel_zooniverse.web import settings as module


def test_the_packaged_app_looks_beside_its_executable(monkeypatch, tmp_path):
    monkeypatch.setattr(module.sys, "frozen", True, raising=False)
    monkeypatch.setattr(module.sys, "executable", str(tmp_path / "app"))

    assert module._env_files()[0] == tmp_path / ".env"


def test_from_the_code_it_looks_beside_the_module():
    assert module._env_files()[0] == Path(module.__file__).parent / ".env"
