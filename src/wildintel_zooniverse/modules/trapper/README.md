# trapper — what the app asks of Trapper

Navigating it (research project → classification project → collection → deployments), choosing which images of an upload
go to Zooniverse (`shared/sampling.py` says the rules, shared with `camtrapdp`) and importing an export's observations (`domain/imports.py`).

## Its contract

`TrapperService` (`domain/ports.py`): `connection_defaults`, `resolve_credentials`, `save_credentials`,
`test_connection`, `list_research_projects`, `list_classification_projects`, `list_collections`, `list_deployments`,
`selections_stream`, `preview_stream`, `media_index_stream`, `observation_index_stream`, `check_files`,
`import_stream`.

## What it refuses

`ValueError` for missing credentials, a collection that isn't in the project or a file that isn't a CSV. What Trapper
itself refuses, or a failed connection, comes as a `TrapperError` (`domain/errors.py`): the adapter translates the
SDK's and the network's errors.

## How it is made

- `domain/` — how a candidate image is cached (`cached_images.py`), the rules of the import, the contract and the ports (`TrapperServer`, `ImportFiles`).
- `application/use_cases.py` — the contract over the ports, the sessions' cache and the settings.
- `infrastructure/` — `sdk.py` (wildintel-trapper-sdk) and `import_files.py`.

The web app has `/api/trapper` (`entrypoints/api/trapper.py`); `entrypoints/wiring/trapper.py` puts it together.
