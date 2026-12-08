# classifications — from Zooniverse's volunteers to Trapper observations

Writes a workflow's classifications as the observations CSV Trapper imports. The rules are said in `domain/export.py`;
how each workflow is read and voted, in `domain/registry.py`, `mappings.py`, `extractor.py` and `voter.py`.

## Its contract

`ClassificationsExportService` (`domain/ports.py`): `default_output_dir`, `export_stream`.

## What it refuses

`UnsupportedWorkflow`: a workflow with no mapping nor voter.

## How it is made

- `domain/` — the rules, the contract and the ports (`ZooniverseExports`, `TrapperObservations`, `Downloads`,
  `ExportFiles`).
- `application/use_cases.py` — the run of an export.
- `infrastructure/` — the download (`web_downloads.py`) and the files (`export_folders.py`).

Trapper is asked through the contract of its module (`infrastructure/trapper_observations.py`). Zooniverse is not a
module yet: its adapter is in `entrypoints/wiring/classifications.py` meanwhile.
