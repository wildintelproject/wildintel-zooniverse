# zooniverse — what the app asks of Zooniverse

The account, its projects, subject sets, subjects and workflows; downloading subject sets; and what a subject is
(`domain/subjects.py`: its file name, and which Trapper media).

## Its contracts

`ZooniverseService` (`domain/ports.py`): the account's operations — `test_connection`, `list_projects`,
`list_subject_sets`, `list_workflows`, `workflow_name`, `subject_set_info`, `iter_subjects`, `classifications_export`,
`generate_classifications_export`, `new_client`, `create_subject`, `update_subject_metadata`, `write_retryable` — and
`connection_defaults`, `resolve_credentials`, `save_credentials`, `find_subject_set`, `get_or_create_subject_set`,
`lookup`, `page`.

`SubjectDownloadsService`: `default_output_dir`, `download_stream`.

## What it refuses

`ValueError` for missing credentials. What Zooniverse itself refuses, or a failed connection, comes as a
`ZooniverseError` (`domain/errors.py`): the adapter translates panoptes-client's and the network's errors.

## How it is made

- `domain/` — the subjects' rules, the contracts and the ports (`ZooniverseServer`, `ImageDownloads`).
- `application/` — `use_cases.py` and `downloads.py`.
- `infrastructure/` — `panoptes.py` and `http_images.py`.

The web app has `/api/zooniverse` (`entrypoints/api/zooniverse.py`); `entrypoints/wiring/zooniverse.py` puts it
together.
