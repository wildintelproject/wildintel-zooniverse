# metadata — updating a subject set's metadata from Trapper

wildintel-tools' update-metadata, with a dry run. `domain/changes.py` says what a subject's metadata should be.

## Its contract

`MetadataService` (`domain/ports.py`): `update_settings`, `update_stream`.

## How it is made

- `domain/` — the expected metadata, the run's records and the contract.
- `application/use_cases.py` — the run and its threads.

Zooniverse, Trapper and the settings are asked through the contracts of their modules, so its `infrastructure/` has no adapters.
The web app has `/api/metadata` (`entrypoints/api/metadata.py`); `entrypoints/wiring/metadata.py` puts it together.
