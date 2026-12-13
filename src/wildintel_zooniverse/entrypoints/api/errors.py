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
from wildintel_zooniverse.modules.settings.domain.rules import InvalidSettings
from wildintel_zooniverse.shared.logging_setup import debugging

logger = logging.getLogger(__name__)

T = TypeVar("T")


def log_foreseen(log: logging.Logger, message: str, exc: BaseException) -> None:
    """Warns of an error the app raises on purpose. A bug is not warned of here: ``http_error`` and ``stream_error`` log it
    with its traceback, once.

    Args:
        log: The logger of the router.
        message: What failed, with one ``%s`` for the error.
        exc: The error.
    """
    if is_foreseen(exc):
        log.warning(message, exc, exc_info=debugging())


def refusal(log: logging.Logger, message: str, exc: BaseException) -> HTTPException:
    """The answer for an error at the start of a call: what is foreseen is warned of and answered; a bug goes up to the
    handler of the unforeseen, which logs it with the method and the path that failed.

    Args:
        log: The logger of the router.
        message: What failed, with one ``%s`` for the error.
        exc: The error.

    Returns:
        The answer, for what is foreseen.

    Raises:
        BaseException: the error itself, when it is a bug.
    """
    if not is_foreseen(exc):
        raise exc
    log_foreseen(log, message, exc)
    return http_error(exc)


def http_error(exc: BaseException) -> HTTPException:
    """The answer for an error: what is foreseen keeps its status and words (the settings that can't be, a 422 with their
    fields); a bug is a 500 whose traceback is in the log."""
    if isinstance(exc, InvalidSettings):
        return HTTPException(422, {"message": str(exc), "errors": exc.errors})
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
        log_foreseen(logger, f"{service} call failed: %s", exc)
        raise http_error(exc) from exc
