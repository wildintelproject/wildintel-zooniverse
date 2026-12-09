# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""What can go wrong with Zooniverse. The adapters turn panoptes-client's and the network's errors into these, keeping
their words."""


class ZooniverseError(Exception):
    pass


class ZooniverseRefused(ZooniverseError):
    """Zooniverse answered, and said no."""


class ZooniverseLoginFailed(ZooniverseRefused):
    pass


class ZooniverseNetworkFailed(ZooniverseError):
    """The request or its answer got lost: it may work if asked again."""


class ZooniverseUnreachable(ZooniverseNetworkFailed):
    pass


class ZooniverseTimedOut(ZooniverseNetworkFailed):
    pass
