# Errors

Every error of the web API is a *problem detail* ([RFC 9457](https://www.rfc-editor.org/rfc/rfc9457)), sent as
`application/problem+json`: `type` (the kind, one of the entries below, or `about:blank`), `title`, `status`,
`detail` (what happened, as the app shows it) and `instance` (the address asked). A stream that fails ends with
`{"type": "error", "detail": …, "problem": …}`.

## The backup can't be made or restored { #backup-refused }

The file is not a backup, is damaged, or comes from a newer version. The detail says which.

## The report is not there { #report-missing }

It was deleted, or the address is not a report's.

## The report is not had in that format { #report-format }

A report is downloaded as `json` or `csv`.

## No such config { #unknown-config }

It was removed. Choose another in **Settings → Config**.

## The settings are not valid { #invalid-settings }

A value of the settings can't be, or the settings file is corrupt. `errors` says each field and what is wrong with it (never the value that was typed).

## The Camtrap DP package can't be used { #camtrap-package-refused }

It can't be read, or it is not a Camtrap DP package. The detail says why.

## The config can't have that name { #bad-config-name }

A name needs at least one letter or digit.

## The unfinished run is not there { #session-missing }

It finished or was discarded. Start a new one.

## The workflow can't be exported { #workflow-not-exportable }

The app has no mapping nor voter for it. The detail lists the workflows it can export.

## Trapper refused it { #trapper-refused }

Trapper answered with an error that has no kind of its own. The detail says what it said.

## Trapper refused the account { #trapper-not-authorized }

Check the username and password in **Settings → Data sources**.

## Trapper doesn't allow it { #trapper-forbidden }

The account has no permission on that resource.

## Trapper doesn't have it { #trapper-not-there }

The project, collection or deployment is not there.

## Trapper failed { #trapper-failed }

Trapper answered with an error of its own. Try again later.

## Trapper can't be reached { #trapper-unreachable }

Check the server address and the connection.

## Trapper took too long to answer { #trapper-timed-out }

Try again later.

## Trapper took too long to import the file { #trapper-import-timed-out }

Trapper may still be importing it: check the observations in Trapper before importing again, or raise the import timeout in the settings.

## Zooniverse could not do it { #zooniverse-error }

Zooniverse failed in a way that has no kind of its own. The detail says what happened.

## Zooniverse refused the account { #zooniverse-not-authorized }

Check the username and password in **Settings → Data sources**.

## The conversation with Zooniverse got lost { #zooniverse-network-failed }

The request or its answer was lost on the way. It may work if asked again.

## Zooniverse refused it { #zooniverse-refused }

A wrong account, or something Zooniverse doesn't allow. The detail says which.

## Zooniverse can't be reached { #zooniverse-unreachable }

Check the connection.

## Zooniverse took too long to answer { #zooniverse-timed-out }

Try again later.

## There is no folder picker { #no-folder-picker }

This computer has no dialog to choose folders: type the path.

## The request is not valid { #invalid-request }

A field is missing or wrong: `errors` lists them (where and what is wrong, never the value that was sent). At the end of a stream (which answered 200), it also says that the app refused a value — missing credentials, a choice not made —, and the detail says which.

## The request is not for this computer { #wrong-host }

The app answers only `127.0.0.1`, `localhost` and `[::1]`.

## The page was not opened by the app { #not-opened-by-the-app }

Close it and open the app again, or open the address it printed when it started.

## The request is not of this page { #not-same-origin }

What changes something is only answered when it comes from the page the app serves, not from another page of this computer (another port of `127.0.0.1`).

## The app failed { #server-error }

Download the log (**Settings → General**) and report the problem.
