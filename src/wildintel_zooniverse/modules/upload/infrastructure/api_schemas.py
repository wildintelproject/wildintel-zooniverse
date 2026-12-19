# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""What the web API of the upload module receives and answers: the models of its routes (#191)."""
from __future__ import annotations

from pydantic import BaseModel, Field

from wildintel_zooniverse.shared.credentials import TrapperCredentials, ZooniverseCredentials


class UploadRunRequest(BaseModel):
    task_id: str
    # Blank fields fall back to settings.toml, as everywhere else — and
    # Trapper's URL to the session's own.
    trapper: TrapperCredentials = Field(default_factory=TrapperCredentials)
    zooniverse: ZooniverseCredentials = Field(default_factory=ZooniverseCredentials)
    # Also skip the images already in the subject set, whoever uploaded
    # them — slow: its subjects are listed first, 100 per request.
    skip_in_subject_set: bool = False
