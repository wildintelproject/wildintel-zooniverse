# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""What can go wrong with Trapper. The adapter turns the SDK's and the network's errors into these, keeping their words."""


class TrapperError(Exception):
    """Trapper refused something, or couldn't be asked."""


class TrapperUnauthorized(TrapperError):
    pass


class TrapperForbidden(TrapperError):
    pass


class TrapperNotFound(TrapperError):
    pass


class TrapperFailed(TrapperError):
    """An error of the server itself (5xx)."""


class TrapperUnreachable(TrapperError):
    pass


class TrapperTimedOut(TrapperError):
    pass


class ImportTimedOut(TrapperError):
    """Trapper didn't answer an import in time — it may still be doing it."""


class ImportFailed(TrapperError):
    """Trapper did not import a file; the message is one readable line, with what Trapper said of it."""
