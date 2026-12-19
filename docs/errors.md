# Errors

Every error of the web API is a **problem detail** ([RFC 9457](https://www.rfc-editor.org/rfc/rfc9457)), as
`application/problem+json`, the same as in the other WildINTEL apps:

```json
{
  "type": "https://wildintelproject.github.io/wildintel-zooniverse/latest/errors/#report-missing",
  "title": "The report is not there",
  "status": 404,
  "detail": "'not-a-report' isn't a report.",
  "instance": "/api/reports/not-a-report"
}
```

- `type` is the kind of error: its entry below. An error of no kind of its own is `about:blank`, titled as its status.
- `title` is the same for every error of the kind; `detail` is what happened this time, as the app shows it.
- `status` is the HTTP status. The same kind can come with more than one: the route says which.
- A request that does not match what a route expects, or a setting that can't be, has a member of its own, `errors`: the fields that are
  wrong, each with where it is (`loc`) and what is wrong (`msg`), never the value that was sent. Its `detail` is the same said in one sentence.
- A route that streams its events (NDJSON) ends a failure with `{"type": "error", "detail", "problem"}`: the same problem, with no `status`
  (the answer was a 200 already).
- The OpenAPI (`/openapi.json`) says it of every route: a 4XX, a 422 and a 5XX are a problem.

## The kinds

### `backup-refused`

**The backup can't be made or restored.** The file is not a backup, is damaged, or comes from a newer version. The detail says which.

<small>Raised as `BackupError`.</small>

### `bad-config-name`

**The config can't have that name.** A name needs at least one letter or digit.

<small>Raised as `BadConfigName`.</small>

### `camtrap-package-refused`

**The Camtrap DP package can't be used.** It can't be read, or it is not a Camtrap DP package. The detail says why.

<small>Raised as `CamtrapError`.</small>

### `invalid-request`

**The request is not valid.** A field is missing or wrong: `errors` lists them (where and what is wrong, never the value that was sent). At the end of a stream (which answered 200), it also says that the app refused a value — missing credentials, a choice not made —, and the detail says which.

<small>Raised by the validation of the request.</small>

### `invalid-settings`

**The settings are not valid.** A value of the settings can't be, or the settings file is corrupt. `errors` says each field and what is wrong with it (never the value that was typed).

<small>Raised as `InvalidSettings`.</small>

### `no-folder-picker`

**There is no folder picker.** This computer has no dialog to choose folders: type the path.

<small>Raised as `FolderPickerUnavailable`.</small>

### `not-opened-by-the-app`

**The page was not opened by the app.** Close it and open the app again, or open the address it printed when it started.

<small>Raised by `web.access`, with a 401.</small>

### `not-same-origin`

**The request is not of this page.** What changes something is only answered when it comes from the page the app serves, not from another page of this computer (another port of `127.0.0.1`).

<small>Raised by `web.access`, with a 403.</small>

### `report-format`

**The report is not had in that format.** A report is downloaded as `json` or `csv`.

<small>Raised as `BadFormat`.</small>

### `report-missing`

**The report is not there.** It was deleted, or the address is not a report's.

<small>Raised as `ReportError`.</small>

### `server-error`

**The app failed.** Download the log (**Settings → General**) and report the problem.

<small>Raised for any error that has no other kind, with a 500.</small>

### `session-missing`

**The unfinished run is not there.** It finished or was discarded. Start a new one.

<small>Raised as `SessionMissing`.</small>

### `trapper-failed`

**Trapper failed.** Trapper answered with an error of its own. Try again later.

<small>Raised as `TrapperFailed`.</small>

### `trapper-forbidden`

**Trapper doesn't allow it.** The account has no permission on that resource.

<small>Raised as `TrapperForbidden`.</small>

### `trapper-import-timed-out`

**Trapper took too long to import the file.** Trapper may still be importing it: check the observations in Trapper before importing again, or raise the import timeout in the settings.

<small>Raised as `ImportTimedOut`.</small>

### `trapper-not-authorized`

**Trapper refused the account.** Check the username and password in **Settings → Data sources**.

<small>Raised as `TrapperUnauthorized`.</small>

### `trapper-not-there`

**Trapper doesn't have it.** The project, collection or deployment is not there.

<small>Raised as `TrapperNotFound`.</small>

### `trapper-refused`

**Trapper refused it.** Trapper answered with an error that has no kind of its own. The detail says what it said.

<small>Raised as `TrapperError`.</small>

### `trapper-timed-out`

**Trapper took too long to answer.** Try again later.

<small>Raised as `TrapperTimedOut`.</small>

### `trapper-unreachable`

**Trapper can't be reached.** Check the server address and the connection.

<small>Raised as `TrapperUnreachable`.</small>

### `unknown-config`

**No such config.** It was removed. Choose another in **Settings → Config**.

<small>Raised as `UnknownConfig`.</small>

### `workflow-not-exportable`

**The workflow can't be exported.** The app has no mapping nor voter for it. The detail lists the workflows it can export.

<small>Raised as `UnsupportedWorkflow`.</small>

### `wrong-host`

**The request is not for this computer.** The app answers only `127.0.0.1`, `localhost` and `[::1]`.

<small>Raised by `web.access`, with a 400.</small>

### `zooniverse-error`

**Zooniverse could not do it.** Zooniverse failed in a way that has no kind of its own. The detail says what happened.

<small>Raised as `ZooniverseError`.</small>

### `zooniverse-network-failed`

**The conversation with Zooniverse got lost.** The request or its answer was lost on the way. It may work if asked again.

<small>Raised as `ZooniverseNetworkFailed`.</small>

### `zooniverse-not-authorized`

**Zooniverse refused the account.** Check the username and password in **Settings → Data sources**.

<small>Raised as `ZooniverseLoginFailed`.</small>

### `zooniverse-refused`

**Zooniverse refused it.** A wrong account, or something Zooniverse doesn't allow. The detail says which.

<small>Raised as `ZooniverseRefused`.</small>

### `zooniverse-timed-out`

**Zooniverse took too long to answer.** Try again later.

<small>Raised as `ZooniverseTimedOut`.</small>

### `zooniverse-unreachable`

**Zooniverse can't be reached.** Check the connection.

<small>Raised as `ZooniverseUnreachable`.</small>
