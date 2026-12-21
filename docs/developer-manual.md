# WildINTEL Zooniverse — Developer Manual

---

## Table of Contents

1. [Architecture](#1-architecture)
2. [Development setup](#2-development-setup)
3. [Repository layout](#3-repository-layout)
4. [Backend](#4-backend)
5. [Frontend](#5-frontend)
6. [API reference](#6-api-reference)
7. [Adding a Zooniverse workflow](#7-adding-a-zooniverse-workflow)
8. [Testing](#8-testing)
9. [Building executables](#9-building-executables)
10. [Documentation](#10-documentation)
11. [CI/CD and releases](#11-cicd-and-releases)

---

## 1. Architecture

One Python package, `wildintel_zooniverse`, with its **modules** and two ways into them:

- **web** — a **FastAPI** backend serving a **React** frontend, both on the user's own computer;
- **cli** — the `wildintel-zooniverse` command (**Typer** + rich): wildintel-tools' `zooniverse`
  commands.

The modules do the work and know nothing of either: long operations return **generators of event
dicts**, which the web routers stream to the browser as NDJSON and the command line renders as
progress bars. Both use the same `settings.toml`, sessions and log. Released as a
single executable (PyInstaller) that runs the web app — starting the server and opening the
browser — or, given any argument, the command line.

```mermaid
flowchart LR
    subgraph Computer["User's computer"]
        UI["React frontend<br/>(browser)"] -- "JSON / NDJSON over HTTP" --> API["FastAPI backend"]
        API --> FS[("settings.toml<br/>sessions/<br/>downloads/, exports/")]
    end
    API -- "wildintel-trapper-sdk (httpx)" --> T["Trapper"]
    API -- "panoptes-client" --> Z["Zooniverse (Panoptes API)"]
    API -- "httpx" --> M["Image files<br/>(Trapper storage, Zooniverse CDN)"]
```

(The command line takes the backend's place in the diagram: it calls the same services
directly, in the same process, without HTTP.)

- **No server-side login session.** Every request carries the credentials it needs; blank ones
  fall back to the saved ones in `settings.toml`. Passwords never go back to the browser.
- **Long operations stream.** Previews, uploads, downloads, validations, metadata updates and
  exports answer with `application/x-ndjson`: one JSON event per line, as the work progresses,
  ending with `{"type": "done", …}` — or `{"type": "error", "detail": …}` if it fails midway (the
  HTTP 200 is already sent by then). Errors found before starting — bad credentials, a missing
  session, a folder that can't be created — are plain HTTP errors instead. The request going
  away (the user pressing **Stop**, or closing the tab) stops the work.
- **Wizard sessions are persisted** as JSON manifests on disk (see
  [Sessions](#sessions)), so an upload can be resumed after closing the app.

Stack: Python ≥ 3.12, FastAPI, pydantic 2, Dynaconf, tenacity, panoptes-client,
[wildintel-trapper-sdk](https://github.com/wildintelproject/wildintelproject-trapper-sdk);
React 19, TypeScript, Vite, Tailwind CSS 4, Vitest, oxlint.

### Moving to a hexagonal architecture

The ports-and-adapters layout of wildintel-publisher and wildintel-uploader:

- `modules/<name>/domain/` — plain Python: the rules, the contract (`…Service`) and the ports out.
- `modules/<name>/application/` — the use cases: the contract over the ports.
- `modules/<name>/infrastructure/` — the adapters (files, external APIs) and the models of its web API (`api_schemas.py`: what its routes receive and answer, #191).
- `entrypoints/api/` — the routers, which ask for a contract as `FromDishka[…]`.
- `entrypoints/cli/` — the command line.
- `entrypoints/wiring/` — the one place that chooses each adapter (Dishka). `container.py` holds the app's one container, which
  the command line asks too.

The modules:
[`reports`](https://github.com/wildintelproject/wildintel-zooniverse/blob/development/src/wildintel_zooniverse/modules/reports/README.md),
[`backup`](https://github.com/wildintelproject/wildintel-zooniverse/blob/development/src/wildintel_zooniverse/modules/backup/README.md),
[`sessions`](https://github.com/wildintelproject/wildintel-zooniverse/blob/development/src/wildintel_zooniverse/modules/sessions/README.md),
[`settings`](https://github.com/wildintelproject/wildintel-zooniverse/blob/development/src/wildintel_zooniverse/modules/settings/README.md),
[`classifications`](https://github.com/wildintelproject/wildintel-zooniverse/blob/development/src/wildintel_zooniverse/modules/classifications/README.md),
[`trapper`](https://github.com/wildintelproject/wildintel-zooniverse/blob/development/src/wildintel_zooniverse/modules/trapper/README.md),
[`zooniverse`](https://github.com/wildintelproject/wildintel-zooniverse/blob/development/src/wildintel_zooniverse/modules/zooniverse/README.md),
[`upload`](https://github.com/wildintelproject/wildintel-zooniverse/blob/development/src/wildintel_zooniverse/modules/upload/README.md),
[`camtrapdp`](https://github.com/wildintelproject/wildintel-zooniverse/blob/development/src/wildintel_zooniverse/modules/camtrapdp/README.md),
[`validation`](https://github.com/wildintelproject/wildintel-zooniverse/blob/development/src/wildintel_zooniverse/modules/validation/README.md),
[`updates`](https://github.com/wildintelproject/wildintel-zooniverse/blob/development/src/wildintel_zooniverse/modules/updates/README.md) and
[`metadata`](https://github.com/wildintelproject/wildintel-zooniverse/blob/development/src/wildintel_zooniverse/modules/metadata/README.md). `shared/` holds what every part may use (folders, log, version, desktop, retries, id lists, the sampling of images and its criteria).
`web/` is the server that hosts the API: `web/main.py` makes the app with `create_app(container)`, and `app` is the one uvicorn runs. `tests/unit/app/test_architecture.py` holds the rules between layers, and which
modules each one may use; new code goes into a module.

What modules pass each other are dataclasses of their domain (a Trapper selection, the upload criteria, the settings),
not `Any`. Pydantic validates at the edges — the API's request models, a session's manifest, `settings.toml` — and the
records check their own rules.

What is shaped as JSON — listings, subjects, the events of a run, reports — is a `TypedDict` in its module's
`domain/records.py`, so it is saved and sent as before; JSON with no fixed shape is a `Document` (`shared/documents.py`).
**Types.** Every module keeps to its types, and CI checks it (`uv run mypy`, over the modules listed in `[tool.mypy]`,
`pyproject.toml`): the shared kernel, each module, the entry points, `web/` and `wzcli`. A new module joins the list when
mypy finds nothing in it.


## 2. Development setup

Requirements: [uv](https://docs.astral.sh/uv/), Node.js ≥ 18 (20 in CI), git.

The Trapper SDK is used from a **sibling clone** while both are developed together
(`pyproject.toml`'s `[tool.uv.sources]`), so clone both side by side:

```bash
git clone https://github.com/wildintelproject/wildintel-zooniverse
cd wildintel-zooniverse
./setup.sh                                # see below
uv run wzcli dev                           # backend :8768 + frontend :5175, hot reload
```

`setup.sh` checks git, installs uv if it's missing, clones the SDK next to the project
(`../wildintel-trapper-sdk`, branch `development`) if it isn't there, and installs the backend's
(`uv sync`) and the frontend's (`npm install`) dependencies — skipping the frontend, with a
warning, without Node.js 18+. It can be run again at any time.

Open <http://localhost:5175>. The backend's own OpenAPI docs are at
<http://localhost:8768/docs>. In dev mode, edits in the SDK clone reload the backend too.

`uv run wildintel-zooniverse …` runs the user's command line — see the
[command-line manual](user-manual-cli.md). `wzcli` (`src/wildintel_zooniverse/wzcli.py`) is the
development one:

| Command | What it does |
|---|---|
| `uv run wzcli dev` | Backend and frontend together, hot reload. |
| `uv run wzcli backend serve [dev\|prod\|debug] [-p PORT]` | The backend alone. `debug` waits for a debugger (debugpy) on port 5678. |
| `uv run wzcli backend test [-v] [-k …]` | Backend tests (pytest). |
| `uv run wzcli frontend dev\|build\|preview\|test\|lint\|types` | Frontend via npm (installing its dependencies first if needed). |
| `uv run wzcli docs serve\|build` | This documentation (`build` is strict, as in CI). |
| `uv run wzcli dump-source [-o FILE] [--split] [--max-kb 500]` | The app's source code (`src/wildintel_zooniverse`) in one text file, or with `--split` in `name-001.txt`, `name-002.txt`… of at most `--max-kb` (500 by default). |
| `uv run wzcli package build [-f FORMAT] [-v VERSION]` | This system's package into `dist/` — see [Building executables](#9-building-executables). |

!!! note "Why not `cli`"
    wildintel-trapper-sdk, installed in the same environment, already has a top-level `cli`
    module and `cli` command; a second one would shadow it — or be shadowed — depending on the
    install order. Hence `wzcli`.

The backend port is `WILDINTEL_ZOONIVERSE_WEB_PORT` (8768 — one above wildintel-publisher's,
so both run side by side); the log level `WILDINTEL_ZOONIVERSE_WEB_LOG_LEVEL`. Both can also go
in `src/wildintel_zooniverse/web/.env` or `~/.config/wildintel_zooniverse_web/.env` (see
`web/settings.py`).

!!! note "Two kinds of settings"
    `web/settings.py` is the **server's** (port, log level, CORS — environment variables).
    the `settings` module is the **app's** own `settings.toml` (accounts, transfer tuning, defaults —
    the ⚙️ page, and `wildintel-zooniverse config`).

## 3. Repository layout

```text
wildintel-zooniverse/
├── src/wildintel_zooniverse/
│   ├── modules/                 # reports, backup, sessions, settings, classifications, trapper, zooniverse, upload, validation, metadata, updates — domain / application / infrastructure
│   ├── entrypoints/
│   │   ├── api/                 # one router per area — thin: resolve credentials, map errors, stream
│   │   │   ├── api_schemas.py   # what several modules share of what the API receives and answers (the rest: modules/<name>/infrastructure/api_schemas.py)
│   │   │   └── problems.py      # the errors (RFC 9457)
│   │   ├── cli/
│   │   │   ├── app.py           # the Typer app: config, sessions, lookups…
│   │   │   ├── commands_upload.py   # estimate-upload, analyze-sequences, import
│   │   │   ├── commands_zooniverse.py  # export, download_ss, update-metadata, check-*…
│   │   │   ├── common.py        # credentials, id options, the Trapper selection from ids, errors
│   │   │   ├── id_parsing.py    # id lists from text, CSVs and reports (the frontend's mediaIds.ts)
│   │   │   └── render.py        # event streams → rich progress bars
│   │   └── wiring/              # what puts each module together
│   ├── shared/                  # folders, log, version, desktop, retries, id lists, sampling, infrastructure helpers
│   ├── web/
│   │   ├── main.py              # FastAPI app: routers + the built frontend as static files
│   │   ├── app_entry.py         # executable entry point: the web app — or, with arguments, the CLI
│   │   ├── access.py            # who the API answers
│   │   └── settings.py          # the server's settings (env vars / .env)
│   └── wzcli.py                 # the development CLI (uv run wzcli …)
├── tests/unit/                  # pytest — Trapper and Zooniverse always faked
├── frontend/
│   └── src/
│       ├── api.ts               # every backend call, and the NDJSON stream reader
│       ├── types.ts             # the backend's models, in TypeScript
│       ├── pages/               # Wizard, Settings, Utils and each tool's page
│       ├── components/          # forms and panels shared by pages
│       └── test/                # Vitest setup and fixtures
├── docs/                        # this documentation (MkDocs Material)
├── .github/workflows/           # CI, docs, release
├── wildintel-zooniverse.spec    # PyInstaller
├── setup.sh                     # installs everything for development
├── mkdocs.yml
└── CHANGELOG.md
```

## 4. Backend

### Services

What the app does is in `modules/`, one folder per subject, each with its own README saying its contract. The web
routers and the command line ask them through those contracts.

### panoptes-client and threads

panoptes-client keeps the *current* client **per thread** (`Panoptes._local` is a
`threading.local`), while FastAPI runs each sync request on any thread of its pool. So:

- `PanoptesServer._connected()` (`modules.zooniverse`) keeps one logged-in client per credentials, and makes it
  current for the calling thread (`with client:`) on every call.
- Worker pools (uploads, metadata updates) give **each thread its own client**
  (`new_client`), so no two threads refresh the same OAuth token at once.
- Lazy listings (`Subject.where(...)`) fetch later pages with `Panoptes.client()` — iterate them
  through `_iter_with(client, …)`, which makes the client current for each page.
- panoptes-client only saves attributes that were **assigned**: `subject.metadata = {...}`, never
  `subject.metadata[k] = v`.

### The upload pipeline

`UploadService.run_stream()` (`modules.upload`), deployment by deployment:

```mermaid
flowchart LR
    T["Trapper:<br/>deployment's media +<br/>observations"] --> S["sampling"] --> D["download pool<br/>(N threads)"]
    D -- "file on disk" --> U["upload pool<br/>(M threads)"]
    U --> R[("uploaded.jsonl")]
    U --> Z["Zooniverse subject"]
```

- A `Transfer` does the two steps: `ZooniverseTransfer` for real, `DryRunTransfer` simulated.
- `Pipeline` runs downloads and uploads on pools of their own, bounded by a semaphore: at most
  N + M files on disk. Each image yields `step` events as each step starts, then one `image`
  event.
- Each step goes through `RetryPolicy.call()`; `download_retryable` / `ZooniverseService.write_retryable` say
  which errors are worth retrying. Stopping sets a cancel event: retries waiting give up, no new
  attempt starts.
- Each uploaded image is appended to the session's `uploaded.jsonl` by its worker, right away;
  a new run skips those.

### Sessions

The `sessions` module keeps `Documents/wildintel-zooniverse/sessions/<task_id>/session.json`, merged
section by section as the wizard goes: `selected` → `filtered` → `destination` → `uploading` →
`done`. Only `done` means finished (its directory is removed on the next listing); anything
else is offered back on startup. An id names a folder, so only UUIDs are accepted. Writes are atomic (`.tmp` + rename). No credentials, ever.

### Logging

`logging_setup` sets up a console handler and a rotating file handler
(`~/.config/wildintel-zooniverse/logs/wildintel-zooniverse.log`, 5 MB × 5) on the root logger,
at the level of **⚙️ → General** (`GENERAL.log_level` in `settings.toml`) — or of
`WILDINTEL_ZOONIVERSE_WEB_LOG_LEVEL`, which wins when set. Saving the settings calls
`apply_level()`: no restart needed.

- Every module logs to `logging.getLogger(__name__)`. **Info** for what the user started and how
  it ended (a run, its totals); **Debug** for each step (each image ↓/↑, each Trapper query, each
  subject); **Warning** for what failed but was handled — with
  `exc_info=logging_setup.debugging()`, so tracebacks appear at Debug only.
- The executable runs uvicorn with `log_config=None`, so its logs go through the same handlers;
  in development (`wzcli`) uvicorn keeps its own console output, and gets the file handler too.
- The access log hides `/api/health` (polled every 10 s) below Debug; `httpcore`, `urllib3`
  and similar stay at Info even at Debug.
- panoptes-client calls `logging.basicConfig()` on import; `configure()` removes that stray
  console handler so nothing is printed twice.

### Streaming endpoints

The pattern every NDJSON endpoint follows:

```python
events = service.run(...)              # checks up front — errors raise here → HTTP error
def lines():
    try:
        for event in events:
            yield json.dumps(event) + "\n"
    except Exception as exc:          # midway — the 200 is already sent
        yield problems.stream_error(exc, ...)   # {"type": "error", "detail", "problem"}
    finally:
        events.close()                 # stops the work when the client goes away
return StreamingResponse(lines(), media_type="application/x-ndjson")
```

Services return a generator whose `finally` shuts its thread pools down.

### Errors

Every error is a problem detail (RFC 9457), built in `entrypoints/api/problems.py`: raise an `HTTPException`
*from* the error behind it, and its class gives the kind (`KINDS`). A new kind needs its entry in
[API errors](errors.md); a test checks it. Streams end with `problems.stream_error(...)`.

### Local access

`web/access.py` answers only this computer's `Host` names and adds `Cross-Origin-Resource-Policy: same-origin`
to every answer. The packaged app also makes a token at start and opens the browser at `/?token=…`, which sets
the cookie the API then asks for (`/api/health` stays open; `/openapi.json`, `/docs` and `/redoc` ask for it too). What changes something is answered
only when `Sec-Fetch-Site` says it is of this origin (a 403 `not-same-origin`): a browser sends the cookie to every port of `127.0.0.1`. The token and the
cookie are compared with `access.same`, which accepts any character. In development (`wzcli`) there is no token.

## 5. Frontend

The header says where you are (`components/Trail.tsx`: a page calls `usePageTrail`) and offers the language
(`i18n.ts`, `locales/en.json`). English is the only language, and only the header is translated so far.

- `App.tsx` — the top bar, and which page shows: welcome, unfinished sessions, the wizard, or
  settings (shown over the rest, which stays mounted — nothing in progress is lost).
- `pages/WizardPage.tsx` — the upload wizard's steps. Its forms stay mounted (hidden) once
  shown, so **Back** keeps their state. *Retrieve classifications* and *Utils* open their own
  pages in place of the wizard.
- `api.ts` — every call. `streamNdjson()` reads an NDJSON response line by line, handing each
  event to a callback; resolves on `done`, rejects on `error`, and aborts with an
  `AbortSignal`.
- Progress panels reduce the stream's events into their state with a `reduce(run, event)`
  function — `UploadRunPanel`, `DownloadSubjectSetsPage`, `ValidationPage`, … follow the same
  shape.
- Shared pieces: `TrapperSelectionForm`, `UploadCriteriaForm`, `ZooniverseProjectPicker`,
  `ProgressBar`, `OptionCards`.

## 6. API reference

The full, live reference is FastAPI's own, at `/docs` while the backend runs. In short:

| Method | Path | What it does |
|---|---|---|
| GET | `/api/health`, `/api/version` | Health check; the running version. |
| GET | `/api/version/check` | Whether a newer release exists on GitHub (a 200 with `error` set when it could not be found out — offline, GitHub's rate limit — so the page offers a retry). |
| GET, PUT | `/api/settings` | The ⚙️ settings (never passwords; a blank one keeps the saved one). |
| GET, DELETE | `/api/settings/log` | The current log file; deleting it (and its rotated copies) starts a new one. |
| PUT | `/api/settings/show-welcome` | Shows or hides the welcome page. |
| PUT | `/api/settings/default-research-project` | Sets the research project the wizard chooses by itself. |
| GET, DELETE | `/api/reports`, `/api/reports/{id}` | The reports of the runs (`…/download` as JSON or CSV). |
| GET | `/api/backup/download` | A backup of the configs (`?reports=true` for the reports too). |
| POST | `/api/backup/read`, `/api/backup/restore` | What a backup holds; restores it (`?replace=true`). |
| GET | `/api/trapper/config` | Saved Trapper server and user. |
| POST | `/api/trapper/test-connection` | Checks — and saves — Trapper credentials. |
| POST | `/api/trapper/research-projects`, `…/classification-projects`, `…/collections`, `…/deployments` | Trapper navigation. |
| POST | `/api/trapper/upload-preview` | *NDJSON* — per-deployment counts of what the criteria keep. |
| GET | `/api/zooniverse/config` | Saved Zooniverse user. |
| POST | `/api/zooniverse/test-connection` | Checks — and saves — Zooniverse credentials. |
| POST | `/api/zooniverse/projects`, `…/subject-sets`, `…/workflows` | Zooniverse navigation. |
| POST | `/api/zooniverse/workflow-export` | A workflow's latest classifications export. |
| GET | `/api/sessions` | Unfinished sessions. |
| POST | `/api/sessions/selection`, `…/criteria`, `…/destination` | Saves a wizard step into its session. |
| DELETE | `/api/sessions/{task_id}` | Discards a session. |
| POST | `/api/upload/dry-run`, `/api/upload/start` | *NDJSON* — the upload, simulated or real. |
| POST | `/api/zooniverse/subjects/lookup`, `…/subjects/page` | The Subjects utility: subjects by id; a page of a subject set's. |
| GET | `/api/zooniverse/download-defaults` | The default downloads folder. |
| POST | `/api/zooniverse/download-subject-sets` | *NDJSON* — Download subject sets. |
| POST | `/api/validation/subject-set` | *NDJSON* — Validation & audit. |
| POST | `/api/metadata/update` | *NDJSON* — Update metadata (`dry_run` by default). |
| POST | `/api/export/classifications` | *NDJSON* — Retrieve classifications (the CSV). |
| POST | `/api/export/open-folder` | Opens the export folder — or, with `path`, one export's folder inside it — in the OS's file manager. Nothing outside the export folder can be opened. |
| POST | `/api/export/import` | *NDJSON* — imports the CSVs into Trapper (the SDK's `import_classifications`). |

### The API contract

The OpenAPI of the app is a file the frontend makes its types from, as in wildintel-uploader and camtrap-verify: `frontend/openapi.json` is what
`/openapi.json` says, and `frontend/src/api.generated.ts` is made from it by openapi-typescript. After changing a route or a schema, write both again
(a test and CI fail otherwise):

```bash
uv run wzcli frontend types      # frontend/openapi.json and frontend/src/api.generated.ts

# the same, by hand
(cd src && uv run python -m wildintel_zooniverse.web.openapi)   # frontend/openapi.json
(cd frontend && npm run api:types)                              # frontend/src/api.generated.ts
```

Every route that answers JSON says what it answers: its `response_model` is a schema of the `api_schemas.py` of its module (`modules/<name>/infrastructure/`, the `…Answer` classes next to the
schemas of what its routes receive), or of `entrypoints/api/api_schemas.py` for what several modules share, as a module may not use another's; `TrapperCredentials` and
`ZooniverseCredentials`, which many requests are made of, are in `shared/credentials.py`. They are made from the records the service gives, and `tests/unit/app/test_api_contract.py` fails for a route that does not
(the files and the streams are the only ones that answer without one). The schemas of the answers are made of `shared.answers.Answer` and the routes answer with
`response_model_exclude_unset=True` (#177), as in wildintel-uploader and camtrap-verify: a key the route leaves out stays out, and one it gives that its schema
does not say yet is passed on as it is (`extra="allow"`), never dropped. A key the route may leave out has `= None` in the schema, and **a schema never asks for more
than the domain guarantees**: it asks for a key only if every record the domain accepts has it (see `test_what_the_domain_accepts_the_answers_say_too`).

**Exact answers** (#201), as in wildintel-uploader (#251) and camtrap-verify (#189 to #195): the schemas of the modules whose answers the app builds itself are made of `shared.answers.ExactAnswer`, which refuses a key it does not say (`extra="forbid"`), so a route that answers one key more is a 500 and a test fails. They are the modules named in `EXACT_MODULES` of `test_api_contract.py`, which holds each of them to it and keeps the rest out: `camtrapdp`, `classifications`, `settings`, `trapper`, `updates`, `zooniverse` and the answers shared by the routes (`entrypoints`). A module joins when it is looked at and **its data is built by the app**: the adapters of Trapper and Panoptes build their dictionaries key by key, and what the user's files add (the `metadata` of a subject) is a free document. `sessions`, `reports` and `backup` stay an `Answer` on purpose: they read manifests, reports and zips that another version may have written, and a new key there must not turn an answer into a 500 (that is what #175 was). A route of an exact module has to be reached by a test that reads what it answers, or its `forbid` is never checked.

A schema says that its fields with a default are **always** in the answer with `model_config = ConfigDict(json_schema_serialization_defaults_required=True)`
(#178, as `DeploymentOfSession` does in wildintel-uploader): the OpenAPI, and the types made from it, then take them as required. It goes only on a schema whose
route answers every one of them; a key a route may leave out has `= None` and no option. No schema of this app has a default other than `None`, so none uses it.

`frontend/src/api.contract.ts` (#195), as in wildintel-uploader and camtrap-verify, says for each answer that `frontend/src/types.ts` types by hand that what the backend answers (`api.generated.ts`) can be used as that type: `npm run build` — and CI — stop compiling when a route changes what it answers, and the hand-written type or the route is the one to fix. What a route leaves out is not `null` (it answers with `response_model_exclude_unset`), so a key the schema may leave out is `?: T | null` in `types.ts`, and a page reads it as absent. What the domain enumerates from a constant of its own is a `Literal` in the schema (`BackupItemAnswer.kind`); what is read from a file on disk stays a `str`, as the file may come from another version, and the line of the contract leaves it out with the reason (`Without<…>`, which, unlike `Omit`, keeps the index signature of `extra="allow"`). A free record (`dict[str, Any]`, as `selection`) cannot be checked either, and is left out in the same way. A new route that answers a type of `types.ts` gets its line.

**What a route receives** is Pydantic's own (#187): a model of a request ignores a key it does not know and reads a value as its field says (`"3"` is a 3),
so that a client that sends one more key does not break, and the frontend sends what its types say. The exception is a body that **changes only what it
sends** — a partial update, which reads `model_dump(exclude_unset=True)` —: there an unknown key is refused, `model_config = ConfigDict(extra="forbid")`, as a typo
would answer "saved" and save nothing, and the model says why in its docstring, as `PreferencesRequest` does in camtrap-verify. No body of this app is one today.
Making a model strict can break a client, so each one is a change of its own.

The types of the pages are still those of `frontend/src/types.ts`, written by hand; checking them against these schemas is what `src/api.contract.ts` does in
wildintel-uploader, and is the next step.

## 7. Adding a Zooniverse workflow

A workflow's classifications can only be exported with a **mapping** and a **voter** — its
questions and species are its own. In `src/wildintel_zooniverse/modules/classifications/domain/`:

1. **Mapping** (`mappings.py`) — a dictionary from every Zooniverse choice of the workflow to its
   Trapper name. Start from `**COMMON` (`NOANIMAL` → `"blank"`, `HUMANORVEHICLE` → `"human"`,
   `OTHERSPECIES` → `"animal"`, `UNRECOGNIZABLE` → `"unknown"`) and add the species → scientific
   names; a choice not listed reads as `"unknown"`. The one `AnnotationsExtractor`
   (`extractor.py`) takes it — there is no extractor to subclass. Only if the annotations aren't the
   usual survey-task shape would the extractor need to change.
2. **Voter** (`voter.py`) — `SpeciesVoter` does the whole vote; a workflow's voter only says how
   a tie is broken (`_rank`): subclass `Workflow29186AnnotationsVoter` (first voted wins) or
   `Workflow29187AnnotationsVoter` (alphabetical), or write one if it votes differently.
3. **Register** them in `registry.WORKFLOWS`: `Workflow(label, mapping, voter)`.
4. **Test** it in `tests/unit/test_annotations.py` — a few typical classifications and
   the observations they must give.

Neither the frontend nor the command line needs a change: the workflow becomes *exportable* in
their lists.

## 8. Testing

```bash
uv run pytest                           # backend (or: uv run wzcli backend test)
uv run mypy                             # the type checker, over what [tool.mypy] lists — run by CI too
cd frontend && npm test                 # frontend (Vitest)
cd frontend && npx tsc -b && npm run lint
```

- **Backend** — `tests/unit/`, FastAPI's `TestClient`. Trapper (`modules.trapper.infrastructure.sdk._client`)
  and panoptes-client are **always faked**: no test touches the network. `conftest.py` points
  `HOME` and the config/documents folders at a temporary directory, so tests never touch a real
  `settings.toml` or sessions.
- **Command line** — `tests/unit/test_cli.py`, Typer's `CliRunner`, with the modules' contracts
  patched: the commands must turn their options into the calls the web app makes.
- **Frontend** — each page/component has a `*.test.tsx` next to it; `api` is mocked with
  `vi.mock`, and streaming calls are driven by the test (`send()` an event, `finish()`).

- **License header** — every source file (Python, TypeScript and the screenshots' JavaScript) starts with the
  three SPDX lines of the other WildINTEL repositories (`SPDX-FileCopyrightText`, `SPDX-License-Identifier:
  GPL-3.0-or-later` and `Project`), after a shebang if it has one. `tests/unit/test_spdx_headers.py` fails
  for a file without them.

## 9. Building executables

The frontend is built first, then PyInstaller bundles the package with it (as `static`), from
the spec every platform uses, `wildintel-zooniverse.spec` at the root:

```bash
cd frontend && npm ci && npm run build && cd ..
uv run pyinstaller wildintel-zooniverse.spec --distpath build/dist --workpath build/work               # one file (.exe, .dmg)
WZ_ONEDIR=1 uv run pyinstaller wildintel-zooniverse.spec --distpath build/dist --workpath build/work   # a folder (AppImage)
```

Its entry point, `web/app_entry.py`, starts the web app when run with no arguments and the
command line when run with any: one executable is both.

The version shown by the app comes from `src/wildintel_zooniverse/_version.py`
(`__version__ = "X.Y.Z"`), which the release workflow writes from the tag; without it, the
installed package's (`pyproject.toml`), else `dev`. It's not committed.

`uv run wzcli package build` does all of that for the current system — the frontend, the
executable with the version (`--version`, or the current git tag, or `0.0.0-dev`), and the
package — into `dist/`: an AppImage on Linux (needs
[appimagetool](https://github.com/AppImage/appimagetool/releases) on the `PATH`), the portable
`.exe` on Windows, the `.dmg` on macOS.

Each release builds its packages, each on its own system (PyInstaller doesn't
cross-compile):

| Package | Built on | From |
|---|---|---|
| `wildintel-zooniverse-X.Y.Z-linux-x86_64.AppImage` | Ubuntu 22.04 — runs on distributions with glibc 2.35 or newer | the folder build, packed with [appimagetool](https://github.com/AppImage/AppImageKit) |
| `wildintel-zooniverse_X.Y.Z_amd64.deb` and `wildintel-zooniverse-X.Y.Z-1.x86_64.rpm` | the same Ubuntu 22.04 | the same folder build, packed with [fpm](https://fpm.readthedocs.io/) by `tools/packaging/linux-packages.sh` (the release runs it; `wzcli package build` does not make them) |
| `wildintel-zooniverse-X.Y.Z-windows-x64.exe` | Windows | the one-file build, portable |
| `wildintel-zooniverse-installer-X.Y.Z-windows-x64.exe` | Windows | the same one-file build, in a wizard made by [Inno Setup](https://jrsoftware.org/isinfo.php) from `installer/windows.iss` (already on the runner) |
| `wildintel-zooniverse-X.Y.Z-macos-arm64.dmg` | macOS (Apple Silicon) | the one-file build, in a disk image |

None is signed: Windows SmartScreen and macOS Gatekeeper warn about them the first time.

## 10. Documentation

This site: MkDocs Material, in `docs/` (`mkdocs.yml`), versioned with
[mike](https://github.com/jimporter/mike).

```bash
uv run mkdocs serve          # http://127.0.0.1:8000, live reload
uv run mkdocs build --strict
```

`docs/changelog.md` includes `CHANGELOG.md`: keep release notes there only.

### Screenshots

The web manual's screenshots (`docs/img/screenshots/`) are generated, not taken by hand:

```bash
uv run wzcli docs screenshots                  # builds the frontend, then every screenshot
uv run wzcli docs screenshots export subjects  # only these
```

`tools/screenshots/capture.py` serves the built frontend and drives it with Playwright, through
the same steps a user takes. `tools/screenshots/mock_api.js` replaces `fetch` in the page with a
fake backend that uses sample data: no Trapper, no Zooniverse, no account. Streaming endpoints
send their events and can be held open (`hold: true`), so a screenshot shows a run midway.
Screenshots are 1100 px wide, in dark mode, with an `en-GB` locale. Long pages are cropped to the
part that matters (`save(…, top=, bottom=)`).

When the UI changes, run it again and review the images. When a new step or label breaks a
screenshot, it's reported as failed, and `_failed-NAME.png` shows where it stopped. Playwright
uses the system's Chrome or Chromium if it finds one, otherwise its own
(`uv run playwright install chromium`).

## 11. CI/CD and releases

The repository is <https://github.com/wildintelproject/wildintel-zooniverse>. Work is merged into
**`development`**; **`main`** holds what is released.

**A push to `development` runs nothing**: its tests, documentation and packages are run by hand,
from GitHub's **Actions** tab → the workflow → **Run workflow**, choosing the branch.

| Workflow | Runs on its own | By hand | What |
|---|---|---|---|
| `ci.yml` | Pushes and pull requests to `main` | ✓ | Backend tests; frontend type check, lint, tests and build; docs build. |
| `docs.yml` | Docs changes on `main`, `v*` tags | ✓ | Publishes this site to GitHub Pages with mike — see [Documentation versions](#documentation-versions). |
| `release.yml` | `v*` tags | ✓ | Runs the tests, builds the packages — Linux AppImage, `.deb` and `.rpm` (x86_64), Windows portable `.exe` and installer (x64), macOS `.dmg` (Apple Silicon) — and publishes a GitHub release, or (by hand) the rolling **dev** pre-release. |

!!! warning "The Trapper SDK in CI"
    `pyproject.toml` takes the SDK from `../wildintel-trapper-sdk`. Every workflow clones it
    there first, from GitHub, at the ref in the repository variable **`TRAPPER_SDK_REF`**
    (`development` if unset) — so whatever this app needs from the SDK must be **pushed**
    there. Once the SDK has a release with it, point `[tool.uv.sources]` at its tag instead
    and drop that step.

### Documentation versions

The site is versioned with mike; the selector in its header switches between versions:

| Version | Published from |
|---|---|
| `dev` | `docs.yml` run by hand on `development` |
| `main` | every docs change on `main` (or run by hand on it) |
| `X.Y.Z` | the tag `vX.Y.Z` — the newest one also aliased `latest` |

The root URL (<https://wildintelproject.github.io/wildintel-zooniverse/>, the app's **? Help**)
opens the default version: `latest` once there's a release, else `main`, else `dev` — so it never
404s, whichever branches exist.

### Making a release

1. Move the notes under **Upcoming release** in `CHANGELOG.md` to a new
   `### [X.Y.Z](…compare/vA.B.C...vX.Y.Z) - YYYY-MM-DD` section, and bump `version` in
   `pyproject.toml`.
2. Merge `development` into `main`.
3. Tag it on `main` — `release.yml` fails on a tag whose commit isn't there:
   `git switch main && git pull && git tag vX.Y.Z && git push origin vX.Y.Z`.
4. `release.yml` builds everything and creates the release, its notes taken from that
   `CHANGELOG.md` section; `docs.yml` publishes the docs as `X.Y.Z`, aliased `latest` — the new
   default version.

Running `release.yml` by hand on `development` (*Run workflow*) refreshes the **dev**
pre-release: the `dev` tag is moved to that commit, and its notes are **Upcoming release**. The
version defaults to `0.0.0-dev+<commit>`; give another one if you want.
