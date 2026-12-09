# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The errors of a call to Trapper or Zooniverse, as the routers raise them."""
from __future__ import annotations

import logging
from collections.abc import Callable
from typing import TypeVar

from fastapi import HTTPException

from wildintel_zooniverse.entrypoints.error_messages import status_and_words
from wildintel_zooniverse.shared.logging_setup import debugging

logger = logging.getLogger(__name__)

T = TypeVar("T")


def http_error(exc: BaseException) -> HTTPException:
    return HTTPException(*status_and_words(exc))


def call(fn: Callable[[], T], service: str) -> T:
    try:
        return fn()
    except Exception as exc:
        logger.warning("%s call failed: %s", service, exc, exc_info=debugging())
        raise http_error(exc) from exc
