# validation — auditing a subject set

On its own, or compared with a Trapper collection. `domain/report.py` says what is checked.

## Its contract

`ValidationService` (`domain/ports.py`): `validate_stream`.

## How it is made

- `domain/` — the checks, the report and the contract.
- `application/use_cases.py` — the run. It keeps the last subject sets listed, for the comparison to start from.

Zooniverse and Trapper are asked through the contracts of their modules, so its `infrastructure/` has no adapters. The web app
has `/api/validation` (`entrypoints/api/validation.py`); `entrypoints/wiring/validation.py` puts it together.
