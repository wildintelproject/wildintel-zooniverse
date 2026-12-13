# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The errors of a call to Trapper or Zooniverse, as the routers raise them."""
from __future__ import annotations

import logging
from collections.abc import Callable
from typing import TypeVar

from fastapi import HTTPException

from wildintel_zooniverse.entrypoints.error_messages import is_foreseen, status_and_words
from wildintel_zooniverse.shared.logging_setup import debugging

logger = logging.getLogger(__name__)

T = TypeVar("T")


def http_error(exc: BaseException) -> HTTPException:
    """The answer for an error: what is foreseen keeps its status and words; a bug is a 500 whose traceback is in the log."""
    if not is_foreseen(exc):
        logger.error("Unforeseen error: %s", exc, exc_info=exc)
    return HTTPException(*status_and_words(exc))


def call(fn: Callable[[], T], service: str) -> T:
    """``fn()``, with its foreseen errors as the answers they are. A bug is not hidden as a 400: it goes up to the handler of
    the unforeseen (a 500, its traceback in the log)."""
    try:
        return fn()
    except Exception as exc:
        if not is_foreseen(exc):
            raise
        logger.warning("%s call failed: %s", service, exc, exc_info=debugging())
        raise http_error(exc) from exc
