# backup — backups of the settings and of the reports

A backup is a `.zip` to keep what the app knows, or to move it to another computer. It does not synchronise two
computers.

## Its contract

`BackupService` (`domain/ports.py`): `create`, `read`, `restore`. Its ports are `Archives` (the zip file) and `Kept`
(one kind of what a backup holds).

The web app: `GET /api/backup/download`, `POST /api/backup/read` and `POST /api/backup/restore`, the last two with the
file as the body.

## What a backup holds

`manifest.json`, `configs/<id>.json` and, when asked for, `reports/<id>.json`.

It never holds passwords, the folders of this computer in the settings (where exports are written), images or
unfinished sessions. The reports keep the paths they speak of.

## Restoring

- It adds what is not here, and replaces only when asked. A config and a report are known by their id.
- The whole of it is checked before anything is written; a file with a name no backup has is refused.
- What was written is undone if it stops half way.
- A backup of a newer format is refused.
- The passwords and folders of this computer are kept.

## What it refuses

`BackupError`, whose message says why.

## How it is made

- `domain/` — `archive.py` (the format and its rules) and `ports.py`.
- `application/use_cases.py` — `BackupUseCases`.
- `infrastructure/` — `zip_files.py` and `reports_kept.py` (over the contract of `reports`).

The settings are not a module yet, so their `Kept` is in `entrypoints/wiring/backup.py` until they are.
