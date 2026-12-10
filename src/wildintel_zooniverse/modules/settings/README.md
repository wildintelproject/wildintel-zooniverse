# settings — settings.toml and its configs

The app's settings, in TOML files of the user's config folder: the default one, any extra config, and which one is in
use. A `WILDINTEL_ZOONIVERSE_*` variable of the environment overrides a setting — when it is read (`load`), never when it
is saved: what is changed and written again starts from `load_saved`, the file alone, so a variable (a password, say) is
not copied into `settings.toml`.

## Its contract

`SettingsService` (`domain/ports.py`): `load`, `load_saved`, `save`, `replace`, `set_show_welcome`, `set_default_research_project`, `defaults`, `from_data`,
`to_data`, `secret_fields`, `active_config_id`, `active_config_file`, `list_configs`, `create_config`,
`set_active_config`, `config_file_for`, `config_path`.

## Secrets

A new setting is a field of its section in `infrastructure/schema.py`, with its description; a secret is marked
`json_schema_extra={"secret": True}`. The web app never gets the value of a secret, only whether it is saved, and saving
one left blank keeps the saved one. The download of a config is the exception: it is the file itself.

## What it refuses

`UnknownConfig`, `BadConfigName`, and any value that does not match the schema.

## How it is made

- `domain/` — the rules, the contract and the port `SettingsFiles`.
- `application/use_cases.py` — the contract over the port.
- `infrastructure/` — `schema.py` (the shape of the file, validated with Pydantic) and `toml_files.py`.

The web app has `/api/settings` (`entrypoints/api/app_settings.py`); `entrypoints/wiring/settings.py` puts it together,
and `entrypoints/wiring/config.py` is what the command line uses.

The settings are `Settings` (`domain/models.py`); the schema of their file (`infrastructure/schema.py`) validates them and
is held to the same fields and defaults by a test.
