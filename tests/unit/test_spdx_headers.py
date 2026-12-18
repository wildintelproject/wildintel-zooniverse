# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Every source file carries the license header, as in the other WildINTEL repositories."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCES = [
    ("src", "*.py"), ("tests", "*.py"), ("tools", "*.py"), ("tools", "*.js"),
    ("frontend/src", "*.ts"), ("frontend/src", "*.tsx"),
]
HEADER = ("SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>", "SPDX-License-Identifier: GPL-3.0-or-later",
          "Project: https://github.com/wildintelproject/wildintel-zooniverse")


def test_every_source_file_has_the_license_header() -> None:
    lacking = []
    for folder, pattern in SOURCES:
        for path in (ROOT / folder).rglob(pattern):
            if any(part in {"node_modules", "__pycache__", "dist"} for part in path.parts) or path.name == "api.generated.ts":
                continue                                        # the generated types are made by openapi-typescript, which writes its own header
            head = path.read_text(encoding="utf-8").split("\n")[:5]
            if not all(any(line.endswith(expected) for line in head) for expected in HEADER):
                lacking.append(str(path.relative_to(ROOT)))
    assert not lacking, f"Without the SPDX header: {lacking}"
