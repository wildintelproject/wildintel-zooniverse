# upload — a session's images, from Trapper to Zooniverse

For real or as a dry run. `application/use_cases.py` says how a run goes and `domain/subject.py` what subject each image
becomes.

## Its contract

`UploadService` (`domain/ports.py`): `load_run`, `transfer_settings`, `run_stream`.

## What it refuses

`SessionMissing` (a `LookupError`): no such session. `ValueError`: the session has no destination yet.

## How it is made

- `domain/` — the subject, the run, the contract and the ports (`Transfers`, `SessionRuns`).
- `application/` — `use_cases.py` (the run) and `pipeline.py` (the threads, and the simulated transfer).
- `infrastructure/` — the real transfer (`zooniverse_transfer.py`) and reading a session's records (`session_records.py`).

Trapper, Zooniverse, the sessions and the settings are asked through the contracts of their modules. The web app has
`/api/upload` (`entrypoints/api/upload.py`); `entrypoints/wiring/upload.py` puts it together.
