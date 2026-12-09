# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
def test_settings_file_is_created_with_defaults_and_round_trips(tmp_path):
    from wildintel_zooniverse.entrypoints.wiring import config

    path = tmp_path / "settings.toml"
    settings = config.load_settings(path)
    assert path.is_file()
    assert settings.TRAPPER.base_url is None

    settings.TRAPPER.base_url = "https://trapper.example.org"
    settings.TRAPPER.user_name = "alice"
    config.save_settings(settings, path)

    assert config.load_settings(path).TRAPPER.user_name == "alice"
