# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The records of the settings (domain) and the schema of their file (infrastructure) say the same."""
from dataclasses import asdict, fields

from wildintel_zooniverse.modules.settings.infrastructure.api_schemas import SettingsBody
from wildintel_zooniverse.modules.settings.domain.models import Settings
from wildintel_zooniverse.modules.settings.infrastructure.schema import Settings as Schema


def test_the_schema_has_the_records_fields_and_defaults():
    assert Schema().model_dump() == asdict(Settings())
    for section, info in Schema.model_fields.items():
        record = getattr(Settings(), section)
        assert list(info.annotation.model_fields) == [f.name for f in fields(record)], section


def _fields(model) -> dict:
    """Each section's fields: their types, defaults, limits and descriptions."""
    return {
        section: {name: {k: v for k, v in field.items() if k != "secret"}
                  for name, field in info.annotation.model_json_schema()["properties"].items()}
        for section, info in model.model_fields.items()
    }


def test_the_api_asks_for_what_the_file_takes():
    assert _fields(SettingsBody) == _fields(Schema)
