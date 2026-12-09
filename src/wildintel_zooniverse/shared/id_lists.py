# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""A whitelist and a blacklist of ids — Trapper media ids for an upload,
Zooniverse subject ids for the utilities — as wildintel-tools' --media /
--exclude-media and --white-list / --black-list: with a whitelist, only its
ids; never the blacklist's, even when they're in the whitelist."""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import cast

from wildintel_zooniverse.shared.media import MediaId


@dataclass(frozen=True)
class IdLists:
    # Only these — None: no whitelist.
    include: frozenset[int] | None = None
    exclude: frozenset[int] = frozenset()

    def __post_init__(self) -> None:
        # whatever iterables it is made with, what it holds are sets
        if self.include is not None:
            object.__setattr__(self, "include", frozenset(self.include))
        object.__setattr__(self, "exclude", frozenset(self.exclude))

    @classmethod
    def of(cls, include: Iterable[int] | None, exclude: Iterable[int] | None = None) -> IdLists:
        return cls(
            include=frozenset(include) if include is not None else None,
            exclude=frozenset(exclude or ()),
        )

    @classmethod
    def from_manifest(cls, data: Mapping[str, object] | None) -> IdLists:
        data = data or {}
        return cls.of(cast("list[int] | None", data.get("include")), cast("list[int]", data.get("exclude") or []))

    @property
    def active(self) -> bool:
        return self.include is not None or bool(self.exclude)

    def keeps(self, item_id: MediaId) -> bool:
        return (self.include is None or item_id in self.include) and item_id not in self.exclude
