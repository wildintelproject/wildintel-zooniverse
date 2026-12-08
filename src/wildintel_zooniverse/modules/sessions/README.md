# sessions — a wizard run that can be resumed

What each run of the upload wizard (and of the command line) has chosen and done so far, kept so it can be resumed
after closing the app. The phases are said in `domain/session.py`. It never holds credentials.

## Its contract

`SessionsService` (`domain/ports.py`): `save_selection`, `save_criteria`, `save_destination`, `save_media_lists`,
`save_dry_run`, `save_upload`, `record_uploaded`, `uploaded`, `read`, `list`, `discard`, `cached_deployment`,
`cache_deployment`, `now`.

## What it refuses

`SessionMissing`: no session with that id. Only ids the app makes (UUIDs) are accepted, since an id names a folder.

## How it is made

- `domain/` — what a session is, the contract and the port `KeptSessions`.
- `application/use_cases.py` — the contract over the port.
- `infrastructure/session_folders.py` — a folder per session, in the app's sessions folder.

The web app has `/api/sessions` (`entrypoints/api/sessions.py`); `entrypoints/wiring/sessions.py` puts it together.
