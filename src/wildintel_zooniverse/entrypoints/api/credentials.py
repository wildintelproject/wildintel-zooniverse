# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The credentials of a request, as the routers that talk to Trapper or Zooniverse resolve them."""
from fastapi import HTTPException

from wildintel_zooniverse.entrypoints.api.api_schemas import TrapperCredentials, ZooniverseCredentials
from wildintel_zooniverse.modules.trapper.domain.ports import TrapperService
from wildintel_zooniverse.modules.zooniverse.domain.ports import ZooniverseService


def resolve_trapper(trapper: TrapperService, req: TrapperCredentials) -> tuple[str, str, str]:
    """The address, user and password of Trapper: what the request says, else what is saved.

    Raises:
        HTTPException: 400, there is none of them.
    """
    try:
        return trapper.resolve_credentials(req.url, req.username, req.password)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


def resolve_zooniverse(zooniverse: ZooniverseService, req: ZooniverseCredentials) -> tuple[str, str]:
    """The user and password of Zooniverse: what the request says, else what is saved.

    Raises:
        HTTPException: 400, there is none of them.
    """
    try:
        return zooniverse.resolve_credentials(req.username, req.password)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
