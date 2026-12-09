# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""modules.settings — what the API's tests don't reach."""
import pytest

from wildintel_zooniverse.entrypoints.wiring.container import settings_service
from wildintel_zooniverse.modules.settings.domain.rules import BadConfigName


@pytest.mark.parametrize("config_id", ["..", ".hidden", "../x", "a/b", "a\\b", "C:x", ""])
def test_an_id_that_would_leave_the_configs_folder_is_refused(config_id):
    with pytest.raises(BadConfigName):
        settings_service().config_path(config_id)


def test_every_secret_of_the_schema_is_listed():
    assert settings_service().secret_fields() == {"TRAPPER": ["user_password"], "ZOONIVERSE": ["user_password"]}
