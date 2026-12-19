# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""What the web API of the classifications module receives and answers: the models of its routes (#191)."""
from __future__ import annotations

from pydantic import Field

from wildintel_zooniverse.shared.answers import ExactAnswer
from wildintel_zooniverse.shared.credentials import TrapperCredentials


class ImportToTrapperRequest(TrapperCredentials):
    """An export's observation CSVs, into the classification project they
    were made for. The URL falls back to settings.toml's."""

    classification_project_id: int
    files: list[str] = Field(min_length=1)
    # Mark the imported classifications as approved (wildintel-tools didn't).
    approve: bool = False


class OpenedFolderAnswer(ExactAnswer):
    ok: bool
    path: str
