# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""What each error of Trapper and Zooniverse tells a person, and the HTTP status it is: the web API and the command
line say the same."""
from __future__ import annotations

from wildintel_zooniverse.modules.sessions.domain.ports import SessionMissing
from wildintel_zooniverse.modules.settings.domain.rules import UnknownConfig
from wildintel_zooniverse.modules.trapper.domain import errors as trapper
from wildintel_zooniverse.modules.zooniverse.domain import errors as zooniverse
from wildintel_zooniverse.shared.desktop import FolderPickerUnavailable

# (error, status, words) — {} takes the error's own
_KNOWN = (
    (trapper.TrapperUnauthorized, 401, "Incorrect Trapper username or password."),
    (trapper.TrapperForbidden, 403, "You don't have permission to access this Trapper resource."),
    (trapper.TrapperNotFound, 404, "Trapper resource not found."),
    (trapper.TrapperUnreachable, 502, "Could not connect to the Trapper server: {}"),
    (trapper.TrapperTimedOut, 504, "Timed out connecting to the Trapper server: {}"),
    (trapper.ImportTimedOut, 504, "Trapper didn't answer the import in time: {}"),
    (trapper.TrapperFailed, 502, "{}"),
    (zooniverse.ZooniverseLoginFailed, 401, "Incorrect Zooniverse username or password."),
    (zooniverse.ZooniverseUnreachable, 502, "Could not connect to Zooniverse: {}"),
    (zooniverse.ZooniverseTimedOut, 504, "Timed out connecting to Zooniverse: {}"),
    (zooniverse.ZooniverseNetworkFailed, 502, "{}"),
)


# What the app raises on purpose — the errors of the two services, a value that is not right, and the few that are not
# values (a session or a config that is not there). Anything else, a KeyError or a TypeError, is a bug of the app, whose text
# is not for a person.
FORESEEN = (trapper.TrapperError, zooniverse.ZooniverseError, ValueError, SessionMissing, UnknownConfig, FolderPickerUnavailable)
UNFORESEEN_WORDS = "Something went wrong. The log of the app says what."


def is_foreseen(exc: BaseException) -> bool:
    """Whether the app raises the error on purpose, and what it says is for the person."""
    return isinstance(exc, FORESEEN)


def status_and_words(exc: BaseException) -> tuple[int, str]:
    """The HTTP status of an error and what the person is told.

    Args:
        exc: The error.

    Returns:
        Its own: a 400 with its text for what is foreseen and not known; a 500 with no text of its own for the rest.
    """
    for error, status, words in _KNOWN:
        if isinstance(exc, error):
            return status, words.format(exc)
    if is_foreseen(exc):
        return 400, str(exc)
    return 500, UNFORESEEN_WORDS
