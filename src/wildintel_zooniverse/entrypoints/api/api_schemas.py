# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""What several modules share of the web API: the selection and the criteria of an upload, the references they are made of, and the answers that say a status or a count. What only one module's routes receive and answer is in its infrastructure/api_schemas.py (#191)."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field, TypeAdapter, model_validator

from wildintel_zooniverse.modules.camtrapdp.domain import package as camtrap
from wildintel_zooniverse.modules.sessions.infrastructure.api_schemas import ZooniverseProjectRef
from wildintel_zooniverse.modules.trapper.domain.selection import TrapperSelection as Selection
from wildintel_zooniverse.modules.upload.domain.destination import ZooniverseDestination as Destination
from wildintel_zooniverse.shared.answers import ExactAnswer
from wildintel_zooniverse.shared.credentials import TrapperCredentials, ZooniverseCredentials
from wildintel_zooniverse.shared.sampling import UploadCriteria as Criteria


class NamedRef(BaseModel):
    pk: int
    name: str


class DeploymentRef(BaseModel):
    pk: int
    deployment_id: str
    # How many of its images are in the collection.
    image_count: Optional[int] = None


class TrapperSelection(BaseModel):
    """The Trapper images a run works on — never holds credentials."""

    url: str
    research_project: NamedRef
    classification_project: NamedRef
    collection: NamedRef
    deployments: list[DeploymentRef] = Field(min_length=1)
    # Whether every deployment of the collection was chosen (vs. a subset).
    all_deployments: bool

    def to_domain(self) -> Selection:
        return TypeAdapter(Selection).validate_python(self.model_dump())


class CamtrapSelection(BaseModel):
    """What was chosen of a Camtrap DP package — see modules.camtrapdp.domain.package."""

    source: Literal["folder", "url"]
    location: str = Field(min_length=1)
    title: str
    deployments: list[str] = Field(min_length=1)
    include_private: bool = False

    def to_domain(self) -> camtrap.CamtrapSelection:
        return camtrap.CamtrapSelection(**self.model_dump())


class CamtrapPreviewRequest(BaseModel):
    selection: CamtrapSelection
    criteria: "UploadCriteria"
    detail: bool = False


class SaveSelectionRequest(BaseModel):
    # The session a previous save for this same wizard run already created
    # (going Back and changing the selection) — None mints a new one.
    task_id: Optional[str] = None
    task: Literal["upload"] = "upload"
    source_type: Literal["trapper", "camtrapdp"] = "trapper"
    selection: TrapperSelection | CamtrapSelection

    @model_validator(mode="after")
    def _selection_of_its_source(self) -> "SaveSelectionRequest":
        if isinstance(self.selection, CamtrapSelection) != (self.source_type == "camtrapdp"):
            raise ValueError("The selection is not one of the source.")
        return self


class UploadCriteria(BaseModel):
    """Which of the selection's images get uploaded — see shared.sampling.
    The defaults are wildintel-tools' own."""

    # Seconds between two consecutive images that still keep them in the
    # same sequence.
    max_interval: int = Field(default=90, ge=1)
    # Images kept from each sequence: the first ones, one halfway to the last, and the last.
    images_per_sequence: int = Field(default=5, ge=1)
    # Only images with an observation other than "unclassified". Off by default:
    # an unclassified image has no detections (below the approval threshold, or
    # not processed yet), and leaving it out would shorten its sequence.
    only_classified: bool = False
    # Remove images with humans / vehicles from every sequence but a
    # deployment's first and last.
    remove_middle_humans: bool = True
    remove_middle_vehicles: bool = False
    # A sequence left with only "empty" images (after the removals above) is
    # reduced to its second image — wildintel-tools' own.
    collapse_empty_sequences: bool = False

    def to_domain(self) -> Criteria:
        return TypeAdapter(Criteria).validate_python(self.model_dump())


class UploadPreviewRequest(TrapperCredentials):
    selection: TrapperSelection
    criteria: UploadCriteria
    # Also each deployment's sequences and what became of each image —
    # much more data, only when asked for.
    detail: bool = False
    # This session's own task_id, if it has one yet (it does from the
    # Selection step on) — each deployment's images/observations are then
    # cached for the rest of the session, so tweaking the criteria and
    # previewing again doesn't ask Trapper for them a second time.
    task_id: Optional[str] = None


class SaveCriteriaRequest(BaseModel):
    task_id: str
    criteria: UploadCriteria


class ZooniverseDestination(BaseModel):
    """Where a run's images go — never holds credentials."""

    project: ZooniverseProjectRef
    # As wildintel-tools does: a subject set of the project with this name is
    # reused (subjects are added to it); otherwise one is created.
    subject_set_name: str = Field(min_length=1)

    def to_domain(self) -> Destination:
        return TypeAdapter(Destination).validate_python(self.model_dump())


class SaveDestinationRequest(BaseModel):
    task_id: str
    destination: ZooniverseDestination


class ValidationTrapper(TrapperCredentials):
    """The Trapper images a subject set is compared with — as for an upload.
    The URL falls back to the selection's own."""

    selection: TrapperSelection
    criteria: UploadCriteria


class ValidateSubjectSetRequest(ZooniverseCredentials):
    subject_set_id: int
    # None: only the subject set's own checks (duplicates, unmatched,
    # metadata fields), no comparison with Trapper.
    trapper: Optional[ValidationTrapper] = None


class MetadataTrapper(TrapperCredentials):
    """The Trapper images the subjects' metadata is rebuilt from. The URL
    falls back to the selection's own."""

    selection: TrapperSelection


class UpdateMetadataRequest(ZooniverseCredentials):
    subject_set_id: int
    trapper: MetadataTrapper
    # Only report what would change (the default — it's the safe one).
    dry_run: bool = True
    # Only these subjects (None: no such list), never these.
    include_subjects: Optional[list[int]] = None
    exclude_subjects: list[int] = Field(default_factory=list)


class ExportClassificationsRequest(ZooniverseCredentials):
    workflow_id: int
    # The Trapper images whose observations the classifications update.
    trapper: MetadataTrapper
    # Blank: the app's own exports folder.
    output_dir: Optional[str] = None
    # Make a new classifications export first, instead of the latest one.
    regenerate: bool = False
    # Also save the volunteers' raw answers.
    save_zoo_annotations: bool = True
    # Also keep Zooniverse's own classifications CSV, in the export's folder.
    save_raw_export: bool = False
    # Blank: the settings' own.
    classified_by: Optional[str] = None
    max_file_size_mb: Optional[float] = Field(default=None, gt=0)


class StatusAnswer(ExactAnswer):
    status: str


class DeletedAnswer(ExactAnswer):
    """How many were deleted."""

    deleted: int
