# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""What each error of Trapper and Zooniverse tells a person, and the HTTP status it is: the web API and the command
line say the same."""
from __future__ import annotations

from wildintel_zooniverse.modules.trapper.domain import errors as trapper
from wildintel_zooniverse.modules.zooniverse.domain import errors as zooniverse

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


def status_and_words(exc: BaseException) -> tuple[int, str]:
    for error, status, words in _KNOWN:
        if isinstance(exc, error):
            return status, words.format(exc)
    return 400, str(exc)
