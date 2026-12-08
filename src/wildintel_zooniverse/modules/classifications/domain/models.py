"""wildintel-tools' own models (zooniverse/Schemas.py)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Optional


@dataclass(kw_only=True)
class ClassificationInfo:
    """One volunteer's classification of a subject."""

    classification_id: Optional[str]
    user_name: Optional[str]
    user_id: Optional[str]
    created_at: Optional[str] = None
    annotations: list[Any] = field(default_factory=list)
    subject_name: Optional[str]
    retired: bool = False
    retirement_reason: Optional[str] = None
    sid: int


@dataclass(kw_only=True)
class Zoo2TrapperObservation:
    """One observation voted from the volunteers' classifications."""

    observationType: Literal["animal", "human", "vehicle", "blank", "unclassified", "unknown"]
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
