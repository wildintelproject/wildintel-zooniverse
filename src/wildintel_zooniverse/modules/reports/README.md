# reports — what each run did

A record of what a run of the Utils tasks found and did, kept so it can be looked at, downloaded or deleted
afterwards. What a report holds is said in `domain/report.py`.

## Its contract

`ReportsService` (`domain/ports.py`): `save_run`, `save`, `check`, `put`, `list`, `read`, `as_file`, `delete`, `delete_older_than`.

A run is followed with a `Recorder` (`domain/report.py`): it is fed the events of the run's stream and
`save_run` keeps its report when the stream ends.

## What it refuses

`ReportError` (no such report, or not a report's id) and `BadFormat` (neither json nor csv).

## How it is made

- `domain/` — what a report is, the `Recorder`, the contract and the port `KeptReports`.
- `application/use_cases.py` — the contract over the port.
- `infrastructure/report_files.py` — a JSON file per report, in the app's reports folder.

The web app has `/api/reports` (`entrypoints/api/reports.py`); `entrypoints/wiring/reports.py` puts it together.
