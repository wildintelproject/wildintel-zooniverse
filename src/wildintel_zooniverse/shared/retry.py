# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Retries shared by uploads and downloads — tenacity, as wildintel-tools
uses: exponential backoff, and a way to stop waiting when the user presses
Stop."""
from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from dataclasses import dataclass

from tenacity import (
    Retrying, before_sleep_log, retry_if_exception, sleep_using_event, stop_after_attempt, stop_when_event_set, wait_exponential,
)

logger = logging.getLogger(__name__)


class Stopped(Exception):
    """The run was stopped before this step could (re)start."""


@dataclass(frozen=True)
class RetryPolicy:
    attempts: int
    # Exponential backoff between attempts, in seconds: min_wait, twice
    # that, four times... up to max_wait.
    min_wait: float
    max_wait: float

    @classmethod
    def from_delay(cls, attempts: int, delay: float) -> RetryPolicy:
        return cls(attempts=attempts, min_wait=delay, max_wait=delay * 16)

    def call(self, fn: Callable, *args, retry_if: Callable[[BaseException], bool], cancel: threading.Event):
        """fn(*args), retried while retry_if says the error may go away. Once
        `cancel` is set (the run was stopped), a wait between attempts ends
        at once and no further attempt starts — Stopped is raised instead."""
        def attempt():
            if cancel.is_set():
                raise Stopped("Stopped.")
            return fn(*args)

        return self._retrying(retry_if, cancel)(attempt)

    def _retrying(self, retry_if: Callable[[BaseException], bool], cancel: threading.Event) -> Retrying:
        return Retrying(
            reraise=True,
            stop=stop_after_attempt(self.attempts) | stop_when_event_set(cancel),
            wait=wait_exponential(multiplier=self.min_wait, min=self.min_wait, max=self.max_wait),
            retry=retry_if_exception(retry_if),
            sleep=sleep_using_event(cancel),
            before_sleep=before_sleep_log(logger, logging.WARNING),
        )
