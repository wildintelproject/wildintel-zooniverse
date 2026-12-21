# Changelog

WildINTEL project provides up-to-date release notes for the WildINTEL Zooniverse application on
all supported platforms. This document contains information about recent changes, including new
features, bug fixes, and improvements. It is intended to help users and developers understand the
evolution of the project over time.

You can download the latest version of WildINTEL Zooniverse from the
[releases page](https://github.com/wildintelproject/wildintel-zooniverse/releases).

To report a bug or request a new feature, please open an
[issue](https://github.com/wildintelproject/wildintel-zooniverse/issues).

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## Upcoming release

#### Security
- **The local access of the app is the one of camtrap-verify** (#193): a token or a cookie with a character that is not ASCII is refused (it answered a 500); `/openapi.json`, `/docs` and `/redoc` ask for the cookie like `/api/…`; what changes something is answered only when `Sec-Fetch-Site` says it is of this origin (a 403, the new problem kind `not-same-origin`), because a browser sends the cookie to every port of `127.0.0.1`; a WebSocket asks for the host and the cookie; `allowed_hosts` may have a port; the redirect of the first load keeps the path as it was asked; and the log hides the token whatever its arguments are made of.

#### Added
- **Each release has a Windows installer with a wizard** (#169), `wildintel-zooniverse-installer-X.Y.Z-windows-x64.exe`, made with Inno Setup from the same one-file build as the portable `.exe`, which is still published. It installs for the user with no administrator rights, adds a Start menu entry (and a desktop shortcut if asked), shows the license, and is uninstalled from *Installed apps*. The wizard is in English and Spanish.
- **Each release has a `.deb` and a `.rpm` for Linux** (#170), made on the same Ubuntu 22.04 as the AppImage (an old glibc: they run on many distributions) with `tools/packaging/linux-packages.sh`. They put the app in `/opt/wildintel-zooniverse`, the command `wildintel-zooniverse` (the web app with no arguments, the command line with any) and an entry in the applications menu, and the package manager updates and removes them, leaving nothing.
- **Every route that answers JSON says what it answers** (#175), as in wildintel-uploader and camtrap-verify: its `response_model` is a schema of `api_schemas.py`, so the OpenAPI, and the types the frontend makes from it (`api.generated.ts`), say what each answer holds, and FastAPI keeps an answer to it. A test fails for a route that does not.
- **The OpenAPI of the backend is a file the frontend makes its types from** (#173), as in wildintel-uploader and camtrap-verify: `frontend/openapi.json` and, from it, `frontend/src/api.generated.ts` (openapi-typescript), made by `uv run wzcli frontend types` (which also writes `frontend/openapi.json`), or `npm run api:types` for the types alone. A test and CI fail when they are out of date.

#### Changed
- **The answers that the app builds itself are exact** (#201), as in wildintel-uploader and camtrap-verify: those of `camtrapdp`, `classifications`, `settings`, `trapper`, `updates`, `zooniverse` and the shared `StatusAnswer` and `DeletedAnswer` are made of the new `ExactAnswer` and refuse a key their schema does not say, so a route that drifts from its schema fails a test instead of passing the key on. What the routes answer does not change. `sessions`, `reports` and `backup` stay as they are: they read what another version wrote.
- **`docs/errors.md` tells the kinds of error as in camtrap-verify and wildintel-uploader** (#199): the same introduction (an example of a problem and what each member is), each kind as ``### `slug` `` in the order of the slugs, its title in bold and a `Raised as` line with the exception that raises it. The addresses (`.../errors/#slug`) do not change. The test checks that every kind has its entry and no entry is without a kind, and that each entry says its class.
- **A test fails when a route of the API is `async`** (#197), as in camtrap-verify: the container of Dishka is synchronous and does not inject a coroutine, and the routes are all `def` with `FromDishka`, but nothing said it.
- **The types the frontend writes by hand are checked against what the backend answers** (#195), as in wildintel-uploader and camtrap-verify: `frontend/src/api.contract.ts` has a line for each answer that `types.ts` types (22 of them), and `npm run build` stops compiling when a route changes what it answers. Where a line did not compile, the type now says what the backend sends: a key the schema may leave out is `?: T | null` (the counts of a Trapper collection, `media_license` of a package, `error` of a session or of an update check, the defaults of the settings, the totals and the status of a report, the id of a report read from the file of an older version), and the pages that read one as always there (the collections table, the report details, the list of reports, the wizard that sends the settings back) take it as absent: a collection with no count shows 0, a report with no status shows as stopped. `MediaListsAnswer.include` is required (the session always saves it, `null` for no whitelist), `BackupItemAnswer.kind` is `configs` or `reports`, and the summary of a restoration has one key for each kind. What is read from a file on disk (the phase, the task and the source type of a session, the kind and the status of a report) is still a `str` for the backend, so an unknown one does not turn a list into a 500, and the free records (`selection`, the parameters and entries of a report) are left out of their line.
- **The schemas of the web API are in the infrastructure of their module** (#191), as in wildintel-uploader and camtrap-verify: `modules/<name>/infrastructure/api_schemas.py` has what its routes receive and answer, and `entrypoints/api/api_schemas.py` only what several modules share. `TrapperCredentials` and `ZooniverseCredentials` are in `shared/credentials.py`. The routes and the OpenAPI are the same.
- **`web/main.py` makes the app with `create_app(container)`** (#189), as camtrap-verify does and wildintel-uploader will: `web.main:app` is the same app, and a test can make one with a container of its own.
- **The developer manual says when a model of what a route receives refuses what it does not know** (#187): only a body that changes only what it sends; none of this app is.
- **The tests of the web app are in `tests/unit/app/`** (#185), as in wildintel-uploader and camtrap-verify: the contract of the API, its OpenAPI, its problems, its architecture and its access.
- **The web stack is the same as in wildintel-uploader and camtrap-verify** (#183): `uv.lock` has the same versions of FastAPI, Starlette, Uvicorn, httpx and Pydantic.
- **`problems.py` does the same as in wildintel-uploader and camtrap-verify** (#181): a status HTTP has no name for is titled `Error` and no longer fails the handler that answers it, and an `HTTPException` of a 204 or a 304 is answered with no body.
- **The schemas of the answers are made of `Answer` and the routes answer with `response_model_exclude_unset`** (#177), as in wildintel-uploader and camtrap-verify: a key a route leaves out stays out and one its schema does not say yet is passed on, never dropped. A key the domain does not give (the `criteria`, `destination`… of a session whose steps are not done, the `error` of a report of a run that went well, the `app_version` of a backup that has none) is not in the answer now, where it was `null`. A test fails for a route that does not answer with `exclude_unset`, for a schema that is not an `Answer`, and for a route of the app that those tests do not reach.
- **The developer manual says when a schema of an answer says its defaults are required** (#178), as in wildintel-uploader.

#### Fixed
- **The packaged app reads the `.env` beside its executable** (#205), as camtrap-verify.
- **On Windows the packaged app no longer takes a port where another program listens** (#205), as wildintel-uploader.
- **The errors of a request that is not valid, or of settings that can't be, no longer say what was sent, and the OpenAPI says the media type the API answers** (#171): `errors` had Pydantic's `input`, so a password in a request or in a setting that failed came back in the answer, and a body with `NaN` made the handler fail with a 500; it says now where each field is and what is wrong, nothing else. The OpenAPI said the errors were `application/json`; they are `application/problem+json`, and `Problem` describes `errors`.

## Released

**Note:** The information in past release notes may have been superseded by newer releases.
Please refer to the latest release for the most up-to-date information.

### [0.2.0](https://github.com/wildintelproject/wildintel-zooniverse/compare/v0.1.0...v0.2.0) - 2026-12-14

#### Added
- **Default Zooniverse workflow** in Settings › Citizen Science, next to the default project: Retrieve classifications starts with the project and the workflow chosen. The Utilities that pick a project start with the default project chosen too. A default the account (or the project) no longer has is ignored, and the form is left to be filled as before.
- **`wzcli dump-source`** writes the app's source code — what hangs from `src/wildintel_zooniverse` — to a text file, or, with `--split`, to files of at most 500 KB (`--max-kb`).
- **The path starts at the Menu**, not at Home: the task menu has its own one-step path, every other page hangs from it, and its first step goes back to the menu (#84).
- **Reports dashboard**: every upload, import of classifications and utility with its report — cards by state, search and filter by kind, and a row that opens to the report, to download (CSV/JSON) or delete (#74).
- **Report of each image upload** (`upload` kind): a row per image (media id, deployment, file, status, step and detail), kept when the run ends — also a dry run, a stopped or a failed one. The result of the run offers it as a manifest (.csv). First step of the reports dashboard (#74).
- **The upload panel and its result as wildintel-uploader's**: a message band with its status and the skip option as a
  switch; once the run begins it is all that is shown, and when it ends it gives way to what was saved and what
  next — the main button, and the ways back to the review or the menu. A summary tells the source images, those
  selected and filtered out, and what was left out on the way.
- **Classification projects, collections and Zooniverse projects as labels**, in the same table, by default as labels
  (and as a table, or a search field, with a button).
- **Deployments chosen in a table**, as wildintel-uploader's `PickTable`: search, sortable columns, pages, a
  selection bar (all, none, the matches) with the images they come to, and a view as labels or as a search field.
- **Zooniverse step redesigned** as in wildintel-uploader: the account in use, the project with its id,
  subject sets and a link to its Lab, and the subject set as two cards with whether its name is free.
- **Filters step redesigned** as in wildintel-uploader: cards with the usual values, the frames kept, switches
  for the rules, a live estimate and the media lists as two cards. What was chosen in the earlier steps shows
  as chips under the steps bar.
- **Initial setup** wizard: the way of working, the Trapper and Zooniverse accounts (each checked) and the
  default projects, reviewed before anything is saved. It opens by itself when no account is saved, and is
  in Utilities. The research project is chosen with the selector at the top of the page, not in each form.
- **Normal and expert modes** (Settings › General): normal, the default, hides the advanced options;
  expert shows them all. In normal mode the upload has no Filters step (the criteria of Settings › Sequences
  apply) and no choice of deployments. A research project selector sits at the top of the page, and Settings
  also choose a default Trapper research project and a default Zooniverse project, which the wizard picks by itself.
- **Upload from a Camtrap DP package**: a local folder or the address of its zip, validated with
  frictionless. Images marked as not public are left out unless you ask for them. The
  `examples/camtrapdp` folder has packages to try, as folders and as zips.
- **Backup** (Settings › Backup): a `.zip` with the configs and, if asked, the reports, to keep them
  or move them to another computer, and restoring one. Passwords are never in it.

#### Fixed
- **Last loose ends of the error handling**: opening an export's folder only catches `OSError`; a bug at the start of an upload, export, validation, metadata update or Camtrap DP call goes up to the handler of the unforeseen, which logs the method and the path; and the command line says only what is wrong when the settings file is corrupt, not how to set a value (#163).
- **Error handling, loose ends**: the upload only answers 404 for a `SessionMissing` (a `KeyError` reading a corrupt run is a bug); settings that can't be are a 422 with their fields wherever they are met, not a 400; a bug is logged once with its traceback, not twice; opening a config's folder only catches `OSError`; and the update check opens its HTTP connection for each query instead of keeping one (#161).
- **At the end of a stream, a value the app refuses** (missing credentials, a choice not made) is `invalid-request`, not `server-error`; and the update check only tells "could not check" for what can really fail (the network, GitHub's answer, a body that is not JSON), not for a bug (#159).
- **A bug of the app is a 500, not a 400 with its text**: what the app raises on purpose (the errors of Trapper and Zooniverse, a `ValueError`, a session or a config that is not there) keeps its status and words; any other error — a `TypeError`, a `KeyError` — answers `server-error` without its internal text, with its traceback in the log, also at the end of a stream. The command line still shows the text of any error (#157).
- **Errors with a kind and a status of their own**: a 5xx of Trapper (and a lost conversation with Zooniverse) is a 502, not a 400; a refused Camtrap DP package, a corrupt or invalid settings file (a 422 with its fields), a Zooniverse account refused and a missing session of an upload each have their kind in the documentation; and a test asks one for every error of the domains (#155).
- **Download subject sets no longer queues a whole subject set**: the listing waits when the workers have four subjects each waiting, as the upload does, instead of queueing a hundred thousand at once.
- **Report ids are stamped in UTC**, like the rest of their dates, so they sort by time when the clocks change.
- `wzcli backend serve prod` starts one process, not two: the app keeps its state in memory.
- `TrapperSource` (the address, the account and the selection of an export or a metadata update) is defined once, in the Trapper domain, not in two modules.
- **Retrieve classifications reads the choices from the annotations' structure**, not from their text: an answer with a closing brace or a nested value used to end in a `SyntaxError` and stop the whole export. A choice without answers gets none instead of borrowing the next one's.
- **A classifications export with a file but no address** is asked again with a clear message, instead of an `AssertionError`.
- **Opening an export's folder with a relative path** looks inside the export folder, not in the server's working directory.
- The default research project accepts a body without `pk` (as none); the previews close their counting when the client leaves.
- **Environment variables are no longer written into `settings.toml`**: a `WILDINTEL_ZOONIVERSE_*` variable (a password, say) overrides a setting when it is read, but saving anything from the settings page, the credentials of a connection test, the welcome page switch, `config set` or restoring a backup copied it into the file. What is saved now starts from the file alone.
- **The title of the folder dialog** is passed to the macOS and Windows dialogs as an argument and a variable, not written into their scripts.
- **No browser dialog when leaving a task**: the app's name and the Menu step of the path go where they say, as in wildintel-uploader, with no "Leave this task?" box. What an upload saved can still be resumed from the first page.
- Comparing a subject set with Trapper lists its subjects again when the subject set has changed since its own validation (#120); two reports made in the same second no longer take the same id (#121); `IdLists` always holds sets (#122).
- The link to the report of an upload (**Download the manifest**) shows again: the page stopped reading the stream at its `done` line and never got the one that says the report.
- The command line takes only ASCII digits as ids: `1²` made it fail and `٣` was read as 3.
- An image that is already in Zooniverse is not reported as failed when saving its subject id in the session fails: it counts as uploaded, with a warning in its report row, so that resuming doesn't upload it twice (#115).
- An image whose download can't be prepared (its folder, its name) now fails with its error instead of leaving the upload waiting for ever, and gives its slot back (#114).
- **Unfinished runs**: a request with a made-up id such as `..` could delete folders outside the
  sessions one, reports included. Only the ids the app makes are accepted now.
- **Sampling**: images with no detections (*unclassified*: below the approval threshold in Trapper,
  or not processed yet) are no longer left out of the sequences by default. *Only classified
  images* is now off by default, so a sequence keeps its real length and is not wrongly collapsed
  as empty when some of its images lost their classification. Turn the option on to leave them
  out, as before. Unclassified images can contain people or vehicles, and they are uploaded.

#### Changed
- The API routers no longer import each other to resolve the credentials of a request: `entrypoints/api/credentials.py` does it, and the architecture test says a router imports no other router (#153).
- `http_errors` (the retry rule of the downloads, over `httpx`) moves to `shared/infrastructure/`, which the domain and the use cases may not import — the architecture test says so (#151).
- The cleaning of Trapper's HTML error pages when an import fails moves from the `trapper` domain to its adapter, which raises `ImportFailed` with one readable line; the message the person sees is the same (#149).
- The sampling of images and its criteria (`UploadCriteria`, `Candidate`, `DeploymentSelection`, `DeploymentSummary`) live in `shared/sampling.py`, not in the `trapper` module: Camtrap DP samples its images as Trapper's are, and `camtrapdp` no longer depends on `trapper` (#145).
- The update check (`/api/version/check`) lives in its own module, `updates`: the rules of the releases in its domain, GitHub behind a port and the router only asks for it. Its answer does not change (#142).
- **Retrieve classifications in normal mode has three steps**: the Options step, which only said that the result goes into Trapper, is gone, and Trapper goes straight to Review and export. Expert mode keeps its four.
- **The parts of the Trapper step inside Retrieve classifications have no circle**: the step already has its number, so its parts are plain subheadings with a tick once chosen, not circles inside a circle.
- A report's events are taken in by a table of handlers, one for each kind, instead of a method found by its name: a kind without one cannot be made, and `mypy` and a test see it.
- **Settings › Sequences in the same layout** as Data sources and Citizen Science: its settings in a card, each block with its title and what it is for.
- **Settings › Trapper is now Data sources**, in the same layout as Citizen Science: a tab for each platform — Trapper, the only one for now — with its in-use dot, and the server, the account, the default research project and the downloads in a card.
- **Settings › Zooniverse is now Citizen Science**, laid out like wildintel-uploader's Uploader: a line on what it is, a tab for each platform — Zooniverse, the only one for now — with a dot for it being in use, and the account, the default project, the transfers and the classifications export in a card, each with its title.
- **Settings › Backup in wildintel-uploader's style**: two cards to choose from — *Make a backup* and *Restore a backup* —, the reports as a switch, a box that lists what the backup will hold, and the restoration with its summary of what was added, replaced and kept.
- **Settings › Config** in wildintel-uploader's style: a warning about the plain-text passwords, *Your configs* with their count and a **New config** button, the active one marked *In use* and the others with **Use this one**, and no Save button (a config acts at once).
- **Retrieve classifications** shows the bar of its steps — Zooniverse, Trapper, Options, Review and export — like the upload task, and the parts of its Trapper step are no longer numbered inside the step's own number.
- **Upload images**: each step opens with the title of a page (the same format as the others) instead of a plain heading, the sources are cards with line icons instead of emojis, and *Back* has its arrow in the wizard, in Utilities and in Initial setup (#92).
- **One icon per task and utility**, the same in its menu card and in the path of its page, from a single map and with the glyphs of wildintel-uploader where the two apps share one (upload, utilities, initial setup); the menu has its own too (#83).
- **Retrieve classifications, last step as the upload's**: *Review and export* opens with a summary of what is going to be done, the export runs from it (the summary gives way to the progress), and at the end the result comes with its buttons — retrieve other classifications, or back to the menu (#82).
- **Retrieve classifications, Review and export step**: in normal mode it only covers the import into Trapper — it follows the export by itself, with no extra files — and says so in a summary. Expert mode makes the import the main option and puts the volunteers' answers and the original Zooniverse data together as optional **Extra files** (#81).
- **Retrieve classifications** in normal mode no longer asks which classification export to use: the available one, or a new one made first if there is none; the summary of the step says which. Expert mode keeps the choice (#79).
- **Utilities as wildintel-uploader's cards**: an icon in a rounded tile, an arrow, the title and the description, in three columns and with *Initial setup* first; no emojis, and *Back* with its arrow. The icons are the ones the path of each utility shows (#85).
- The **Reports** dashboard, with its "delete the reports older than…" control, moved from Utilities to Settings, before *Config*, as in wildintel-uploader; expert mode only, like *Backup* and *Config* (#86).
- In **normal mode** the subject set name is not asked for, nor shown as a field: the app builds it and the note says it. Expert mode still lets it be chosen.
- **SPDX license header** (`GPL-3.0-or-later`) at the top of every source file, with a test that every new one has it.
- **Update metadata** matches a subject with its Trapper image as the rest of the app does: also when
  the media id is only in `origin` (`…:media:<id>`). Such subjects were left as unmatched before, and
  are now updated.
- **Security**: the app now opens the browser at an address with a token, and only that browser can use
  it. It answers only requests for this computer, and other sites cannot load what it serves.
- **API errors** are now problem details (RFC 9457, `application/problem+json`), documented in
  *API errors*.
- **Code**: first step towards a hexagonal architecture — the reports of the runs, the
  unfinished runs, the settings, the export of classifications, the upload, the validation, the metadata and
  what is asked of Trapper and Zooniverse are now modules (`modules/reports`, `modules/sessions`,
  `modules/settings`, `modules/classifications`, `modules/trapper`, `modules/zooniverse`,
  `modules/upload`, `modules/validation`, `modules/metadata`); the routers and the command line are in
  `entrypoints/`. The modules pass each other typed records (also the listings, events and reports), Trapper's and Zooniverse's errors are the app's own, and which
  module may use which is tested. Nothing changes for users. Adds the `dishka` dependency.
- **Look of the app**, as the other WildINTEL apps: its own logo (a bear), the same header — with
  where you are and a language button (English only for now) — and footer, a new welcome page that can
  be turned off, a segmented progress bar in the wizard and wider pages.
- **Pages**: every page starts with the same title block (title, what the page is for and a line under
  them), and the header says what the page is beside where you are, on large screens.
- **What do you want to do?** follows WildINTEL Uploader's menu: a card per task, numbered in the order of
  the work, and *Utils* in a bar under them.
- **Settings › General** follows the layout of WildINTEL Uploader: an *About* block with the app's
  name and version, the update check and the links (report a problem, documentation, GitHub, release
  notes), and the log level and the log file together in an *Activity log* card. The log level is
  now picked from option cards instead of a drop-down. Nothing else changes.
- **Sampling**: a sequence of more images than *Images per sequence* keeps its first images (the 3
  first, by default), one halfway between those and the last, and the last, instead of images evenly
  spaced. Fast-crossing species, such as carnivores, are best seen in the first photos.

### [0.1.0] - 2026-10-28

#### Added
- **Several configs**: the settings page has a new *Config* section listing the settings files, the
  active one marked. The **+** button creates a new file with the default values (stored in
  `configs/` next to `settings.toml`), and each card can be activated, opened in the file manager
  (its folder) or downloaded. The whole app, CLI included, reads and saves the active config; the
  original `settings.toml` stays the "Default config".
- **Update** button in the *General* section of the settings page: *Check updates* looks for a newer
  release and, if there is one, becomes *Tap to download X.Y.Z* (the build for your OS); if the check
  can't be done (offline...) it says so and becomes *Tap to retry*.
- **Upload images to Zooniverse** wizard: Trapper research project → classification project →
  collection → deployments; sequence criteria with a per-deployment preview; Zooniverse project and
  subject set (reused if it exists).
- **Dry run** of the upload: every read is real, downloading and uploading are simulated.
- The **upload** itself: download → upload → delete per image, on separate download and upload
  thread pools, with retries (tenacity), live progress per deployment and the files in flight.
- Resumable **sessions**: every uploaded image is recorded as it's uploaded, so stopping or
  closing the app never uploads an image twice.
- **Retrieve classifications**: a workflow's Zooniverse classifications, voted into
  observations, written as a CSV for Trapper's classification import (split by size) — and
  **imported into Trapper** through its API, from the result or right when the export ends.
  Workflows 17553, 29186, 29187 and 31813 (Oder Delta).
- **Utils**: *Download subject sets*, *Validation & audit* (duplicated, unmatched, missing and
  extra images, metadata — and every image uploaded, downloadable as a list of media ids),
  *Update metadata* (with a dry run) and *Subjects* (look subjects up by id, or browse a subject
  set's). *Download subject sets* and *Update metadata* take subject lists: only some subjects,
  or never some.
- A volunteer counts once per image in the export's votes — their first valid classification, in the order
  they were made — also when several subjects of the same image (uploaded twice) vote together. Classifications
  that mix "no animal" with a species are discarded, and the HOWMANY ranges ("11-50", "51+") count their
  lower bound, not their digits.
- Listing a subject set's subjects (Update metadata, Validation, Download) asks again for a page Zooniverse
  fails to give (a 502, a dropped connection), as the settings' upload retries say, instead of stopping the run.
- **Settings** page (⚙️): Trapper and Zooniverse accounts, parallel transfers and retries, the
  export's defaults, and the sequence criteria new uploads start from.
- The CSV's **classificationProbability** column: each observation's probability: its votes over its
  votes plus those of the next species in the ranking (the first runner-up included, even when it is not
  kept) — the same in every workflow, and the one in the observation's comment. Species sharing a photo
  don't penalise each other: with 6 cows, 4 birds and 2 horses the birds get 4 / (4 + 2).
- Importing into Trapper checks each CSV's scientific names against Trapper's species catalog first,
  and reports the unknown ones (with their rows) instead of sending a file Trapper answers with a 500.
  Trapper's HTML error pages are shown as one line.
- Option to also remove **vehicles** from middle sequences.
- Option to **collapse empty sequences**: a sequence left with only "empty" images is reduced to
  its second one — wildintel-tools' own `collapse_empty_sequences`.
- **Analyze sequences** on the filters step: each deployment's sequences and what becomes of each
  image (uploaded, not sampled, removed as a human or a vehicle), with a CSV download —
  wildintel-tools' `analyze-sequences`, with the upload's own criteria.
- **Media lists** for the upload (in the Filters step): only these images, and never these — typed in or loaded from a
  file (a list of ids, a CSV, or a validation report's missing images), kept in the session.
- Option to **skip the images already in the subject set**, whoever uploaded them — slow: the
  subject set's subjects are listed first.
- **Logging**: a log file next to `settings.toml` (rotated), a log level set from the settings'
  new *General* section — applied without restarting — and a *Download log* button. At *Debug*,
  each step of every operation and full error tracebacks.
- **Command line** (`wildintel-zooniverse`): wildintel-tools' `zooniverse` commands —
  `test-connection`, `estimate-upload`, `analyze-sequences`, `import`, `export`, `download_ss`,
  `update-metadata`, the `check-*` commands, `uploaded_media`, `subjectsets`, `workflows`,
  `subjects` — on the web app's core, with its improvements: resumable sessions shared with the
  web app (`import --resume`), media and subject lists from files (`@FILE`), progress bars per
  deployment, and `export --upload` into Trapper. Also `config`, `sessions` and `trapper`
  lookups. The release packages run it when given arguments.
- User documentation for the web app — with screenshots, regenerated from sample data by
  `wzcli docs screenshots` — and for the command line, with animated terminals of its real
  output (termynal, as in Typer's documentation), developer documentation, CI, and
  release packages: Linux AppImage, Windows portable
  .exe and macOS .dmg.

#### Fixed (compared with wildintel-tools)
- Subjects' `Filename`/`image_name` are `{media id}_x_{file}` from the upload on — no
  `update-metadata` pass needed to trace them back to Trapper.
- *Update metadata* saves the metadata (panoptes-client only saves assigned attributes), and
  takes each image's deployment from Trapper instead of guessing it from its name.
- Workflow 17553's voter can be loaded, and votes humans as *Homo sapiens*.
- Workflows 29186/17553 keep the *k* most voted species, not *k+1*.
- "No animal" votes are ignored when volunteers saw several species.
- Humans are *Homo sapiens* in every workflow (29187 wrote *Homo Sapiens*; 29186 made them an
  *animal* called "human").
- Every workflow's voter knows the same observation types (animal, human, vehicle, blank,
  unclassified, unknown) and differs only in how it breaks a tie.
- A subject whose classifications were all discarded no longer stops the whole export.
