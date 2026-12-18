# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The OpenAPI of the web API as a file the frontend makes its types from (#173): ``frontend/openapi.json``, kept in step with the routes by a
test, and ``frontend/src/api.generated.ts``, made from it by ``npm run api:types`` (or ``uv run wzcli frontend types``).

    uv run python -m wildintel_zooniverse.web.openapi      # from src
"""
from __future__ import annotations

import json
from pathlib import Path

FILE = Path(__file__).resolve().parents[3] / "frontend" / "openapi.json"


def schema_text() -> str:
    """The OpenAPI of the app as JSON text, the same every time it is made: keys sorted, two spaces of indentation.

    Returns:
        The text, ending in a newline.

    Examples:
        >>> '"openapi"' in schema_text()
        True
    """
    from wildintel_zooniverse.web.main import app
    app.openapi_schema = None                       # made again, not what an earlier call left
    return json.dumps(app.openapi(), indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def write() -> Path:
    """Writes the OpenAPI where the frontend reads it.

    Returns:
        The file.
    """
    FILE.write_text(schema_text(), encoding="utf-8")
    return FILE


if __name__ == "__main__":
    print(write())
