# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""JSON with no fixed shape: a subject's metadata as someone left it, a file of a backup, a settings file as read. What
has a shape of its own has a record in its module's domain (``domain/records.py``)."""
from __future__ import annotations

Document = dict[str, object]
