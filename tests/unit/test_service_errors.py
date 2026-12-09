# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The adapters turn their libraries' errors into the domain's, and what is retried waits longer each time."""
import threading

import httpx
import pytest
import requests
from panoptes_client.panoptes import PanoptesAPIException
from trapper_client import err

from wildintel_zooniverse.entrypoints.error_messages import status_and_words
from wildintel_zooniverse.modules.trapper.domain import errors as trapper
from wildintel_zooniverse.modules.trapper.infrastructure import sdk
from wildintel_zooniverse.modules.zooniverse.domain import errors as zooniverse
from wildintel_zooniverse.modules.zooniverse.infrastructure import panoptes
from wildintel_zooniverse.shared.retry import RetryPolicy, Stopped


@pytest.mark.parametrize("theirs, ours, status", [
    (err.UnauthorizedError("x"), trapper.TrapperUnauthorized, 401),
    (err.ForbiddenError("x"), trapper.TrapperForbidden, 403),
    (err.NotFoundError("x"), trapper.TrapperNotFound, 404),
    (err.ServerError("x"), trapper.TrapperFailed, 400),
    (err.BadRequestError("x"), trapper.TrapperError, 400),
    (httpx.ConnectError("x"), trapper.TrapperUnreachable, 502),
    (httpx.ReadTimeout("x"), trapper.TrapperTimedOut, 504),
    (httpx.ReadError("x"), trapper.TrapperError, 400),
])
def test_trapper_errors(theirs, ours, status):
    with pytest.raises(trapper.TrapperError) as raised, sdk._translated():
        raise theirs
    assert type(raised.value) is ours
    assert status_and_words(raised.value)[0] == status


@pytest.mark.parametrize("theirs, ours, status", [
    (PanoptesAPIException("Invalid email or password."), zooniverse.ZooniverseLoginFailed, 401),
    (PanoptesAPIException("Subject limit reached"), zooniverse.ZooniverseRefused, 400),
    (requests.ConnectionError("x"), zooniverse.ZooniverseUnreachable, 502),
    (requests.ReadTimeout("x"), zooniverse.ZooniverseTimedOut, 504),
    (requests.TooManyRedirects("x"), zooniverse.ZooniverseNetworkFailed, 400),
])
def test_zooniverse_errors(theirs, ours, status):
    with pytest.raises(zooniverse.ZooniverseError) as raised, panoptes._translated():
        raise theirs
    assert type(raised.value) is ours
    assert status_and_words(raised.value)[0] == status


def test_the_wait_doubles_up_to_its_limit():
    waited = []

    class Waits(threading.Event):
        def wait(self, timeout=None):
            waited.append(timeout)
            return False

    def fails():
        raise ValueError("down")

    with pytest.raises(ValueError):
        RetryPolicy.from_delay(7, 15).call(fails, retry_if=lambda exc: True, cancel=Waits())
    assert waited == [15, 30, 60, 120, 240, 240]


def test_stopping_ends_the_retries():
    cancel = threading.Event()

    def fails_and_is_stopped():
        cancel.set()
        raise ValueError("down")

    with pytest.raises(ValueError):
        RetryPolicy(5, 0, 0).call(fails_and_is_stopped, retry_if=lambda exc: True, cancel=cancel)
    with pytest.raises(Stopped):
        RetryPolicy(5, 0, 0).call(fails_and_is_stopped, retry_if=lambda exc: True, cancel=cancel)
