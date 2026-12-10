# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""A WILDINTEL_ZOONIVERSE_* variable overrides a setting when it is read, and is never written into settings.toml."""
from pathlib import Path

import pytest

from wildintel_zooniverse.modules.settings.application.use_cases import SettingsUseCases
from wildintel_zooniverse.modules.settings.infrastructure.toml_files import TomlSettingsFiles

PASSWORD = "WILDINTEL_ZOONIVERSE_TRAPPER__user_password"
URL = "WILDINTEL_ZOONIVERSE_TRAPPER__base_url"


@pytest.fixture
def settings(tmp_path: Path) -> SettingsUseCases:
    return SettingsUseCases(TomlSettingsFiles(lambda: tmp_path / "settings.toml", lambda: tmp_path / "configs", lambda: tmp_path / "chosen"))


def _text(settings: SettingsUseCases) -> str:
    return settings.active_config_file().read_text(encoding="utf-8")


def test_the_environment_overrides_when_read_but_not_when_the_file_alone_is(settings, monkeypatch):
    settings.load()  # writes the defaults
    monkeypatch.setenv(PASSWORD, "from-env")
    assert settings.load().TRAPPER.user_password == "from-env"
    assert settings.load_saved().TRAPPER.user_password in (None, "")


def test_saving_what_the_page_sends_back_does_not_write_the_environment(settings, monkeypatch):
    settings.load()
    monkeypatch.setenv(PASSWORD, "from-env")
    monkeypatch.setenv(URL, "https://env.example.org")
    page = settings.load()                      # what the page shows: with the variables
    page.TRAPPER.user_password = ""             # a secret is never sent back
    page.GENERAL.show_welcome = False           # the one thing the user changed
    settings.replace(page)
    assert "from-env" not in _text(settings) and "env.example.org" not in _text(settings)
    assert settings.load_saved().GENERAL.show_welcome is False
    assert settings.load().TRAPPER.user_password == "from-env"  # still overriding


def test_a_field_the_user_changes_is_saved_even_if_a_variable_overrides_it(settings, monkeypatch):
    settings.load()
    monkeypatch.setenv(URL, "https://env.example.org")
    page = settings.load()
    page.TRAPPER.base_url = "https://mine.example.org"
    settings.replace(page)
    assert settings.load_saved().TRAPPER.base_url == "https://mine.example.org"


def test_the_small_saves_and_the_credentials_do_not_write_the_environment(settings, monkeypatch):
    settings.load()
    monkeypatch.setenv(PASSWORD, "from-env")
    monkeypatch.setenv(URL, "https://env.example.org")
    settings.set_show_welcome(False)
    settings.set_default_research_project(7)
    assert "from-env" not in _text(settings) and "env.example.org" not in _text(settings)
    assert settings.load_saved().GENERAL.show_welcome is False
    assert settings.load_saved().TRAPPER.default_research_project == 7


def test_a_secret_left_blank_keeps_the_one_in_the_file(settings, monkeypatch):
    saved = settings.load_saved()
    saved.TRAPPER.user_password = "in-the-file"
    settings.save(saved)
    page = settings.load()
    page.TRAPPER.user_password = ""
    page.GENERAL.show_welcome = False
    settings.replace(page)
    assert settings.load_saved().TRAPPER.user_password == "in-the-file"
