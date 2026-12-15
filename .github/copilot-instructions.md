# Instructions for Copilot code review

This repository is `wildintel-zooniverse`: a web app (FastAPI + React in `frontend/`) and a command line
(`wildintel-zooniverse`, `wzcli`) that take camera-trap images from a Trapper collection to a Zooniverse project and
bring the volunteers' classifications back to Trapper as observations. Python 3.12+. It is a sibling of
`wildintel-uploader`, with the same architecture.

## Know this before you comment

- **Modules with layers.** Each folder of `src/wildintel_zooniverse/modules/` has `domain` (pure rules and ports),
  `application` (use cases) and `infrastructure` (adapters). The domain imports no adapter and no web framework. What
  more than one module needs lives in `shared`, said once.
- **Entrypoints only translate.** `entrypoints` and `web` parse input, call a use case and show the result.
- **Uploads are resumable and have a dry run first.** A change must not make an image go twice or leave a subject set
  half written without saying so.
- **Classifications are voted per image.** Ties, no votes and a volunteer who classified twice are the edge cases.
- **There are no automatic CI checks on development on purpose.** CI runs by hand there (and on `main`). The checks
  are `uv run pytest`, `uv run mypy` (the modules listed in `[tool.mypy]`), the frontend (`npm run lint`,
  `npm test`, `npm run build`) and `mkdocs build --strict`.

## What matters most in a review

1. **Credentials.** Passwords and tokens of Zooniverse and Trapper do not reach a log, a report, a session file or an
   error message.
2. **Retries.** A request that may have reached the server and changes data (creating a subject, sending an
   observation) is not retried blindly. Reads can be retried.
3. **Data of the user.** Nothing deletes or overwrites a user's file or a session without being asked. A file is
   written whole (temporary file, then moved).
4. **Paths.** A name that comes from Trapper, Zooniverse or a CSV is not joined to a path without checking it stays
   inside the folder.
5. **A test that fails without the change.** Unit tests need no network.

## Please do not

- Do not ask for a style change that the existing code does not follow.
- Do not report a problem you cannot show: give the input that makes it fail. A comment is a hypothesis that the
  author will reproduce.
- Do not suggest a new dependency for something the standard library already does.
- Do not comment on `uv.lock`, `frontend/package-lock.json` or generated files.
