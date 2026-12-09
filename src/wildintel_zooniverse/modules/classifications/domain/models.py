# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""wildintel-tools' own models (zooniverse/Schemas.py)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Optional

ObservationType = Literal["animal", "human", "vehicle", "blank", "unclassified", "unknown"]

# An extractor's output for a subject: (choices per classification, subject id, [(name, answers), ...])
Opinions = tuple[int, Optional[int], list[tuple[str, dict]]]


@dataclass(kw_only=True)
class ClassificationInfo:
    """One volunteer's classification of a subject."""

    classification_id: Optional[str]
    user_name: Optional[str]
    user_id: Optional[str]
    created_at: Optional[str] = None
    annotations: list[object] = field(default_factory=list)
    subject_name: Optional[str]
    retired: bool = False
    retirement_reason: Optional[str] = None
    sid: int


@dataclass(kw_only=True)
class Zoo2TrapperObservation:
    """One observation voted from the volunteers' classifications."""

    observationType: ObservationType
    scientificName: Optional[str] = None
    classificationProbability: Optional[float] = None
    count: Optional[int] = None
    countNew: Optional[int] = None
    lifeStage: Optional[str] = None
    sex: Optional[str] = None
    behavior: Optional[str] = None
    individualID: Optional[str] = None
    observationTags: Optional[str] = None
    observationComments: Optional[str] = None
