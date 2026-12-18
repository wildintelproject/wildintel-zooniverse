# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Request/response models for the web API: what comes in is validated here, and turned into the domain's records."""
from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import model_validator, BaseModel, Field, TypeAdapter

from wildintel_zooniverse.modules.camtrapdp.domain import package as camtrap
from wildintel_zooniverse.modules.trapper.domain.selection import TrapperSelection as Selection
from wildintel_zooniverse.shared.sampling import UploadCriteria as Criteria
from wildintel_zooniverse.modules.upload.domain.destination import ZooniverseDestination as Destination


class TrapperCredentials(BaseModel):
    # Any of these left blank falls back to settings.toml (see
    # TrapperService.resolve_credentials).
    url: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None


class ClassificationProjectsRequest(TrapperCredentials):
    research_project_pk: int


class CollectionsRequest(TrapperCredentials):
    classification_project_pk: int


class DeploymentsRequest(TrapperCredentials):
    research_project_pk: int
    # The collection's own pk (Trapper's collection_pk) — its deployments are
    # the research project's own with images in it.
    collection_pk: int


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


class CamtrapInspectRequest(BaseModel):
    source: Literal["folder", "url"]
    location: str = Field(min_length=1)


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


class SaveMediaListsRequest(BaseModel):
    task_id: str
    # Only these Trapper media ids are uploaded — None: no such list.
    include: Optional[list[int]] = None
    # These never are.
    exclude: list[int] = Field(default_factory=list)


class ZooniverseCredentials(BaseModel):
    # Either left blank falls back to settings.toml (see
    # ZooniverseService.resolve_credentials).
    username: Optional[str] = None
    password: Optional[str] = None


class SubjectSetsRequest(ZooniverseCredentials):
    project_id: int


class DownloadSubjectSetsRequest(ZooniverseCredentials):
    subject_set_ids: list[int] = Field(min_length=1)
    # Blank: the app's own downloads folder (see
    # SubjectDownloadsService.default_output_dir).
    output_dir: Optional[str] = None
    # Download again images already in the folder.
    overwrite: bool = False
    # Only these subjects (None: no such list), never these.
    include_subjects: Optional[list[int]] = None
    exclude_subjects: list[int] = Field(default_factory=list)


class ZooniverseProjectRef(BaseModel):
    id: int
    name: str
    slug: str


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


class UploadRunRequest(BaseModel):
    task_id: str
    # Blank fields fall back to settings.toml, as everywhere else — and
    # Trapper's URL to the session's own.
    trapper: TrapperCredentials = Field(default_factory=TrapperCredentials)
    zooniverse: ZooniverseCredentials = Field(default_factory=ZooniverseCredentials)
    # Also skip the images already in the subject set, whoever uploaded
    # them — slow: its subjects are listed first, 100 per request.
    skip_in_subject_set: bool = False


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


class WorkflowsRequest(ZooniverseCredentials):
    project_id: int


class WorkflowExportRequest(ZooniverseCredentials):
    workflow_id: int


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


class ImportToTrapperRequest(TrapperCredentials):
    """An export's observation CSVs, into the classification project they
    were made for. The URL falls back to settings.toml's."""

    classification_project_id: int
    files: list[str] = Field(min_length=1)
    # Mark the imported classifications as approved (wildintel-tools didn't).
    approve: bool = False


class LookupSubjectsRequest(ZooniverseCredentials):
    subject_ids: list[int] = Field(min_length=1, max_length=5000)


class SubjectSetPageRequest(ZooniverseCredentials):
    subject_set_id: int
    page: int = Field(default=1, ge=1)


LogLevel = Literal["ERROR", "WARNING", "INFO", "DEBUG"]
Mode = Literal["normal", "expert"]


class GeneralSettingsBody(BaseModel):
    log_level: LogLevel = Field(
        default="INFO",
        description="How much the app logs, to the console and its log file. (GENERAL.log_level)",
    )
    show_welcome: bool = Field(
        default=True,
        description="Whether the welcome page is shown when the app opens: off, it opens straight on the wizard. (GENERAL.show_welcome)",
    )
    mode: Mode = Field(
        default="normal",
        description="Normal shows what most people need; expert shows every option too. (GENERAL.mode)",
    )


class TrapperSettingsBody(BaseModel):
    base_url: Optional[str] = Field(default=None, description="Trapper server URL. (TRAPPER.base_url)")
    user_name: Optional[str] = Field(default=None, description="Trapper username. (TRAPPER.user_name)")
    user_password: Optional[str] = Field(
        default=None, description="Trapper password. (TRAPPER.user_password)"
    )
    default_research_project: Optional[int] = Field(
        default=None, gt=0, description="The research project the wizard chooses by itself, by its pk. (TRAPPER.default_research_project)",
    )
    download_workers: int = Field(default=4, ge=1, le=32, description="Images downloaded at once. (TRAPPER.download_workers)")
    download_attempts: int = Field(default=5, ge=1, le=20, description="Attempts per download. (TRAPPER.download_attempts)")
    download_retry_delay: int = Field(
        default=15, ge=0, le=3600, description="Seconds before the first retry of a download. (TRAPPER.download_retry_delay)",
    )


class ZooniverseSettingsBody(BaseModel):
    user_name: Optional[str] = Field(default=None, description="Zooniverse username. (ZOONIVERSE.user_name)")
    user_password: Optional[str] = Field(
        default=None, description="Zooniverse password. (ZOONIVERSE.user_password)"
    )
    default_project: Optional[int] = Field(
        default=None, gt=0, description="The project the wizard chooses by itself, by its id. (ZOONIVERSE.default_project)",
    )
    default_workflow: Optional[int] = Field(
        default=None, gt=0, description="The workflow of that project the forms choose by themselves, by its id. (ZOONIVERSE.default_workflow)",
    )
    upload_workers: int = Field(default=4, ge=1, le=32, description="Images uploaded at once. (ZOONIVERSE.upload_workers)")
    upload_attempts: int = Field(default=5, ge=1, le=20, description="Attempts per upload. (ZOONIVERSE.upload_attempts)")
    upload_retry_delay: int = Field(
        default=30, ge=0, le=3600, description="Seconds before the first retry of an upload. (ZOONIVERSE.upload_retry_delay)",
    )
    export_classified_by: str = Field(
        default="zooniverse@wildintel-project.org",
        description="Who the exported observations are classified by. (ZOONIVERSE.export_classified_by)",
    )
    export_max_file_size_mb: float = Field(
        default=1.5, gt=0, le=1000,
        description="Largest CSV to import into Trapper, in MB — bigger exports are split. (ZOONIVERSE.export_max_file_size_mb)",
    )
    export_import_timeout: int = Field(
        default=600, ge=30, le=7200,
        description="Seconds to wait for Trapper to import each CSV — it imports it before answering, which takes minutes for a big one. (ZOONIVERSE.export_import_timeout)",
    )
    export_output_dir: Optional[str] = Field(
        default=None,
        description="Folder the exported CSVs are written to — blank: \"exports\" in the app's documents folder. (ZOONIVERSE.export_output_dir)",
    )


class SequencesSettingsBody(BaseModel):
    max_interval: int = Field(default=90, ge=1, description="Max. seconds between images of a sequence. (SEQUENCES.max_interval)")
    images_per_sequence: int = Field(default=5, ge=1, description="Images kept from each sequence. (SEQUENCES.images_per_sequence)")
    only_classified: bool = Field(default=False, description="Only images with a real observation. (SEQUENCES.only_classified)")
    remove_middle_humans: bool = Field(default=True, description="Remove humans from middle sequences. (SEQUENCES.remove_middle_humans)")
    remove_middle_vehicles: bool = Field(
        default=False, description="Remove vehicles from middle sequences. (SEQUENCES.remove_middle_vehicles)",
    )
    collapse_empty_sequences: bool = Field(
        default=False,
        description="Reduce sequences with only 'empty' images to their second image. (SEQUENCES.collapse_empty_sequences)",
    )


class SettingsBody(BaseModel):
    """Every setting, as the settings page sends them. The same fields and limits as the file's schema, which a test holds."""

    GENERAL: GeneralSettingsBody = Field(default_factory=GeneralSettingsBody)
    TRAPPER: TrapperSettingsBody = Field(default_factory=TrapperSettingsBody)
    ZOONIVERSE: ZooniverseSettingsBody = Field(default_factory=ZooniverseSettingsBody)
    SEQUENCES: SequencesSettingsBody = Field(default_factory=SequencesSettingsBody)


# ── What the routes answer (#175) ──
#
# Each JSON route says what it answers with one of these, as ``response_model``: the OpenAPI says it (``frontend/openapi.json``, from which the
# frontend's types are made) and FastAPI checks it — an answer that doesn't hold is an error, not a different shape. They mirror the records
# the services give (the TypedDicts of each module's ``domain/records.py``) and have no limits: what a route sends is not a request.

class OkAnswer(BaseModel):
    ok: bool


class OpenedFolderAnswer(BaseModel):
    ok: bool
    path: str


class StatusAnswer(BaseModel):
    status: str


class DeletedAnswer(BaseModel):
    """How many were deleted."""

    deleted: int


class HealthAnswer(BaseModel):
    status: str


class VersionAnswer(BaseModel):
    current: str


class UpdateCheckAnswer(BaseModel):
    current: str
    latest: Optional[str] = None
    update_available: bool
    release_url: Optional[str] = None
    download_url: Optional[str] = None
    error: Optional[str] = None


# settings

class GeneralSettingsAnswer(BaseModel):
    mode: Mode
    log_level: LogLevel
    show_welcome: bool
    # read-only: where the log goes, and the level the environment sets instead, if any
    log_file: str
    log_level_override: Optional[LogLevel] = None


class TrapperSettingsAnswer(BaseModel):
    """The Trapper settings: never the password, only whether one is saved."""

    base_url: Optional[str] = None
    user_name: Optional[str] = None
    has_password: bool
    default_research_project: Optional[int] = None
    download_workers: int
    download_attempts: int
    download_retry_delay: int


class ZooniverseSettingsAnswer(BaseModel):
    """The Zooniverse settings: never the password, only whether one is saved."""

    user_name: Optional[str] = None
    has_password: bool
    default_project: Optional[int] = None
    default_workflow: Optional[int] = None
    upload_workers: int
    upload_attempts: int
    upload_retry_delay: int
    export_classified_by: str
    export_max_file_size_mb: float
    export_import_timeout: int
    export_output_dir: Optional[str] = None


class SequencesSettingsAnswer(BaseModel):
    max_interval: int
    images_per_sequence: int
    only_classified: bool
    remove_middle_humans: bool
    remove_middle_vehicles: bool
    collapse_empty_sequences: bool


class SettingsAnswer(BaseModel):
    """Every setting, as the settings page shows them (``SettingsBody`` is what it sends back)."""

    GENERAL: GeneralSettingsAnswer
    TRAPPER: TrapperSettingsAnswer
    ZOONIVERSE: ZooniverseSettingsAnswer
    SEQUENCES: SequencesSettingsAnswer


class ShowWelcomeAnswer(BaseModel):
    show_welcome: bool


class DefaultResearchProjectAnswer(BaseModel):
    default_research_project: Optional[int] = None


class BrowseFolderAnswer(BaseModel):
    """The folder that was picked, or none when the picker was cancelled."""

    path: Optional[str] = None


class ConfigInfoAnswer(BaseModel):
    """One settings file the app can run on."""

    id: str
    name: str
    path: str
    active: bool


# backup

class BackupManifestAnswer(BaseModel):
    format: str
    version: int
    app_version: Optional[str] = None
    created_at: Optional[str] = None
    counts: Optional[dict[str, int]] = None


class BackupItemAnswer(BaseModel):
    kind: str
    id: str
    name: str
    here: bool


class BackupContentsAnswer(BaseModel):
    manifest: BackupManifestAnswer
    items: list[BackupItemAnswer]


class OutcomesAnswer(BaseModel):
    added: int
    replaced: int
    kept: int


class RestoreAnswer(BaseModel):
    summary: dict[str, OutcomesAnswer]


# camtrapdp

class DeploymentImagesAnswer(BaseModel):
    deployment_id: str
    images: int
    private: int
    missing: int


class PackageSummaryAnswer(BaseModel):
    source: Literal["folder", "url"]
    location: str
    title: str
    media_license: Optional[str] = None
    deployments: list[DeploymentImagesAnswer]
    other_media: int


# reports

class ReportSummaryAnswer(BaseModel):
    """A report without its entries."""

    id: str
    kind: str
    title: str
    created_at: str
    finished_at: Optional[str] = None
    status: Optional[str] = None
    totals: Optional[dict[str, int]] = None
    entries_total: Optional[int] = None


class ReportAnswer(BaseModel):
    """A report: what a run did, entry by entry (the columns of an entry depend on the kind of run)."""

    id: Optional[str] = None
    kind: str
    title: str
    created_at: str
    finished_at: Optional[str] = None
    status: Optional[str] = None
    error: Optional[str] = None
    parameters: Optional[dict[str, Any]] = None
    totals: Optional[dict[str, int]] = None
    outputs: Optional[dict[str, str]] = None
    entries: list[dict[str, Any]]
    entries_total: Optional[int] = None


# sessions

class MediaListsAnswer(BaseModel):
    include: Optional[list[int]] = None
    exclude: list[int]


class ManifestAnswer(BaseModel):
    """An unfinished session, with what each step of the wizard saved in it (a step that is not yet done is not there)."""

    task_id: str
    created_at: str
    updated_at: Optional[str] = None
    phase: str
    status: str
    error: Optional[str] = None
    task: str
    source_type: str
    selection: dict[str, Any]
    criteria: Optional[dict[str, Any]] = None
    destination: Optional[dict[str, Any]] = None
    media_lists: Optional[MediaListsAnswer] = None
    last_dry_run: Optional[dict[str, Any]] = None
    upload: Optional[dict[str, Any]] = None


# trapper

class TrapperConnectionDefaultsAnswer(BaseModel):
    base_url: Optional[str] = None
    user_name: Optional[str] = None
    has_password: bool


class TrapperConnectionTestAnswer(BaseModel):
    ok: bool
    research_projects_count: int


class TrapperResearchProject(BaseModel):
    pk: int
    name: str
    acronym: Optional[str] = None


class TrapperClassificationProject(BaseModel):
    pk: int
    name: str
    is_active: bool


class TrapperCollection(BaseModel):
    pk: int
    name: str
    status: Optional[str] = None
    total_count: Optional[int] = None
    classified_count: Optional[int] = None
    approved_count: Optional[int] = None


class TrapperDeployment(BaseModel):
    pk: int
    deployment_id: str
    location_id: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    image_count: int


class ResearchProjectsAnswer(BaseModel):
    results: list[TrapperResearchProject]


class ClassificationProjectsAnswer(BaseModel):
    results: list[TrapperClassificationProject]


class CollectionsAnswer(BaseModel):
    results: list[TrapperCollection]


class DeploymentsAnswer(BaseModel):
    results: list[TrapperDeployment]


# zooniverse

class ZooniverseConnectionDefaultsAnswer(BaseModel):
    user_name: Optional[str] = None
    has_password: bool


class ZooniverseAccountAnswer(BaseModel):
    ok: bool
    login: str
    display_name: str


class ZooniverseProjectAnswer(BaseModel):
    id: int
    display_name: str
    slug: str


class ZooniverseSubjectSetAnswer(BaseModel):
    id: int
    display_name: str
    subjects_count: int


class ZooniverseWorkflowAnswer(BaseModel):
    id: int
    display_name: str
    active: bool
    # whether the app can retrieve its classifications (a workflow of the registry)
    exportable: bool


class ProjectsAnswer(BaseModel):
    results: list[ZooniverseProjectAnswer]


class SubjectSetsAnswer(BaseModel):
    results: list[ZooniverseSubjectSetAnswer]


class WorkflowsAnswer(BaseModel):
    results: list[ZooniverseWorkflowAnswer]


class ClassificationsExportAnswer(BaseModel):
    state: Optional[str] = None
    pending: bool
    updated_at: Optional[str] = None
    file_date: Optional[str] = None


class WorkflowExportAnswer(BaseModel):
    """The workflow's latest classifications export, or none when it has never been requested."""

    export: Optional[ClassificationsExportAnswer] = None


class SubjectAnswer(BaseModel):
    id: int
    images: list[str]
    metadata: dict[str, Any]
    subject_sets: list[int]
    created_at: Optional[str] = None
    # the id of the Trapper media it was made of, when it was
    media_id: Optional[int] = None


class SubjectLookupAnswer(BaseModel):
    subjects: list[SubjectAnswer]
    not_found: list[int]


class SubjectPageAnswer(BaseModel):
    subjects: list[SubjectAnswer]
    page: int
    page_count: int
    count: int
    page_size: int


class DownloadDefaultsAnswer(BaseModel):
    output_dir: str
