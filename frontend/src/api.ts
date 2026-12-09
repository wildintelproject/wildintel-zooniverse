// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import type {
  AppSettings, AppSettingsUpdate, BackupContents, Restoration, ConfigInfo, UpdateCheck, ClassificationProject, DownloadEvent, ExportEvent, MetadataEvent, Collection, Deployment, DeploymentCounts, PreviewEvent, ResearchProject, Report, ReportSummary, SessionSummary,
  TrapperImportEvent, TrapperSelection, CamtrapSelection, PackageSummary, Selection, UploadCriteria, UploadEvent, ValidationEvent, ZooniverseDestination, ZooniverseProject, ZooniverseSubjectSet,
  ZooniverseSubjectInfo, ZooniverseWorkflow,
} from './types'
import { isCamtrap } from './types'

/** Said when the API refuses the page: it wasn't opened by the app (see the backend's web.access). */
export const ACCESS_REFUSED = 'wildintel-access-refused'

/** An error of the API, as a problem detail (RFC 9457): what the backend answers every error with. */
export interface Problem {
  /** The kind of error: the address of its entry in the documentation (…/errors/#trapper-unreachable), or about:blank. */
  type: string
  title: string
  status?: number
  detail?: string
  instance?: string
  [member: string]: unknown
}

/** An error of the API: its message is the detail of its problem — what the page shows —, and it keeps the problem,
 * so that a page can tell one kind of error from another (`kind`, the last part of its type). */
export class ApiError extends Error {
  readonly status?: number
  readonly problem?: Problem
  constructor(message: string, problem?: Problem, status?: number) {
    super(message)
    this.name = 'ApiError'
    this.problem = problem
    this.status = status ?? problem?.status
  }

  get kind(): string | undefined {
    const type = this.problem?.type
    return type && type !== 'about:blank' ? type.slice(type.lastIndexOf('#') + 1) : undefined
  }
}

/** The error of a failed answer: its problem, and the detail of it as the message. */
async function failure(r: Response): Promise<ApiError> {
  const text = await r.text().catch(() => r.statusText)
  let problem: Problem | undefined
  try {
    const parsed: unknown = JSON.parse(text)
    if (parsed && typeof parsed === 'object') problem = parsed as Problem
  } catch { /* not JSON: a proxy, the dev server… */ }
  const said = problem?.detail ?? problem?.title ?? text
  const error = new ApiError(typeof said === 'string' ? said : JSON.stringify(said), problem, r.status)
  // by its kind, not by the 401: a wrong Trapper or Zooniverse password is a 401 too
  if (error.kind === 'not-opened-by-the-app') window.dispatchEvent(new Event(ACCESS_REFUSED))
  return error
}

async function req<T>(url: string, options?: RequestInit): Promise<T> {
  const r = await fetch(url, options)
  if (!r.ok) throw await failure(r)
  return r.json() as Promise<T>
}

function post<T>(url: string, body: unknown): Promise<T> {
  return req<T>(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

/** POSTs body and reads the response as NDJSON: every event goes to
 * onEvent; resolves when the stream ends after a {"type": "done"} — what comes
 * after it (the line that says the report) is delivered too — and rejects on
 * {"type": "error"} before it, or with endedEarly if the stream ends without one. */
async function streamNdjson<E extends { type: string }>(
  url: string, body: unknown, onEvent: (event: E) => void, endedEarly: string, signal?: AbortSignal,
): Promise<void> {
  const r = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal,
  })
  if (!r.ok || !r.body) throw await failure(r)
  const reader = r.body.pipeThrough(new TextDecoderStream()).getReader()
  let buffer = ''
  let finished = false
  for (;;) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += value
    const lines = buffer.split('\n')
    buffer = lines.pop() ?? ''
    for (const line of lines.filter(Boolean)) {
      const event = JSON.parse(line) as E
      if (event.type === 'error') {
        if (finished) return // what was asked is done: a failure after it (keeping the report) doesn't undo it
        const failed = event as unknown as { detail: string; problem?: Problem }
        throw new ApiError(failed.detail, failed.problem)
      }
      onEvent(event)
      if (event.type === 'done') finished = true
    }
  }
  if (!finished) throw new Error(endedEarly)
}

/** Blank fields fall back to what's saved in settings.toml (the password is
 * never sent back to the frontend — see services.trapper_service). */
export interface TrapperCredentials {
  url: string
  username: string
  password: string
}

/** Blank fields fall back to what's saved in settings.toml, as for Trapper. */
export interface ZooniverseCredentials {
  username: string
  password: string
}

/** A utility's whitelist (null: none) and blacklist of subject ids. */
export interface SubjectLists {
  include: number[] | null
  exclude: number[]
}

const NO_SUBJECT_LISTS: SubjectLists = { include: null, exclude: [] }

export interface UploadOptions {
  /** Also skip the images already in the subject set, whoever uploaded
   * them — slow: all its subjects are listed first. */
  skipInSubjectSet?: boolean
}

export const api = {
  checkHealth: async (): Promise<boolean> => {
    try {
      const r = await fetch('/api/health')
      return r.ok
    } catch {
      return false
    }
  },

  checkVersion: () => req<{ current: string }>('/api/version'),

  // Asks GitHub whether a newer release exists (only when the user presses the button).
  checkForUpdate: () => req<UpdateCheck>('/api/version/check'),

  trapperGetConfig: () =>
    req<{ base_url: string | null; user_name: string | null; has_password: boolean }>('/api/trapper/config'),

  // save=false: only checks — the credentials aren't written to settings.toml (the settings page has its own Save).
  trapperTestConnection: (creds: TrapperCredentials, save = true) =>
    post<{ ok: boolean; research_projects_count: number }>(`/api/trapper/test-connection${save ? '' : '?save=false'}`, creds),

  trapperResearchProjects: (creds: TrapperCredentials) =>
    post<{ results: ResearchProject[] }>('/api/trapper/research-projects', creds),

  trapperClassificationProjects: (creds: TrapperCredentials, researchProjectPk: number) =>
    post<{ results: ClassificationProject[] }>('/api/trapper/classification-projects', {
      ...creds, research_project_pk: researchProjectPk,
    }),

  trapperCollections: (creds: TrapperCredentials, classificationProjectPk: number) =>
    post<{ results: Collection[] }>('/api/trapper/collections', {
      ...creds, classification_project_pk: classificationProjectPk,
    }),

  // The research project's deployments with images in the collection, each
  // with how many it has there.
  trapperDeployments: (creds: TrapperCredentials, researchProjectPk: number, collectionPk: number) =>
    post<{ results: Deployment[] }>('/api/trapper/deployments', {
      ...creds, research_project_pk: researchProjectPk, collection_pk: collectionPk,
    }),

  // How many of the selection's images the criteria keep — onDeployment
  // gets each deployment's counts as soon as the backend has them (an NDJSON
  // stream); resolves once every deployment is counted. Blank credentials:
  // the ones saved when the connection was tested.
  // With detail, each deployment also lists its sequences and what became
  // of each image — wildintel-tools' analyze-sequences.
  // taskId (once the Selection step has saved one): each deployment's
  // images/observations are cached for the rest of the session, so tweaking
  // the criteria and previewing again doesn't ask Trapper for them again.
  trapperUploadPreview: (
    selection: TrapperSelection, criteria: UploadCriteria,
    onDeployment: (counts: DeploymentCounts) => void, signal?: AbortSignal, detail = false, taskId?: string,
  ): Promise<void> =>
    streamNdjson<PreviewEvent>(
      '/api/trapper/upload-preview', { url: selection.url, selection, criteria, detail, task_id: taskId ?? null },
      (event) => { if (event.type === 'deployment') onDeployment(event) },
      'The preview stopped before every deployment was counted.', signal,
    ),

  // Downloads the package if it is an address, validates it and says what it holds.
  camtrapInspect: (source: CamtrapSelection['source'], location: string) =>
    post<PackageSummary>('/api/camtrapdp/inspect', { source, location }),

  // The same counts as trapperUploadPreview, of a package.
  camtrapPreview: (
    selection: CamtrapSelection, criteria: UploadCriteria,
    onDeployment: (counts: DeploymentCounts) => void, signal?: AbortSignal, detail = false,
  ): Promise<void> =>
    streamNdjson<PreviewEvent>(
      '/api/camtrapdp/preview', { selection, criteria, detail },
      (event) => { if (event.type === 'deployment') onDeployment(event) },
      'The preview stopped before every deployment was counted.', signal,
    ),

  // Runs the session's upload without uploading anything: every event
  // (start, each deployment, each image, done) goes to onEvent as the
  // backend streams it; resolves after "done". Blank credentials: the ones
  // saved when each connection was tested.
  uploadDryRun: (
    taskId: string, onEvent: (event: UploadEvent) => void, signal?: AbortSignal, options: UploadOptions = {},
  ): Promise<void> =>
    streamNdjson<UploadEvent>(
      '/api/upload/dry-run', { task_id: taskId, skip_in_subject_set: options.skipInSubjectSet ?? false }, onEvent,
      'The dry run stopped before it finished.', signal,
    ),

  // Uploads the session's images for real — the same events as the dry
  // run. Aborting the request stops the upload (images already uploaded
  // stay, and are skipped next time).
  uploadStart: (
    taskId: string, onEvent: (event: UploadEvent) => void, signal?: AbortSignal, options: UploadOptions = {},
  ): Promise<void> =>
    streamNdjson<UploadEvent>(
      '/api/upload/start', { task_id: taskId, skip_in_subject_set: options.skipInSubjectSet ?? false }, onEvent,
      'The connection to the upload was lost before it finished.', signal,
    ),

  zooniverseGetConfig: () =>
    req<{ user_name: string | null; has_password: boolean }>('/api/zooniverse/config'),

  // save=false: only checks — the credentials aren't written to settings.toml (the settings page has its own Save).
  zooniverseTestConnection: (creds: ZooniverseCredentials, save = true) =>
    post<{ ok: boolean; login: string; display_name: string }>(`/api/zooniverse/test-connection${save ? '' : '?save=false'}`, creds),

  // The projects the user owns or collaborates on.
  zooniverseProjects: (creds: ZooniverseCredentials) =>
    post<{ results: ZooniverseProject[] }>('/api/zooniverse/projects', creds),

  zooniverseSubjectSets: (creds: ZooniverseCredentials, projectId: number) =>
    post<{ results: ZooniverseSubjectSet[] }>('/api/zooniverse/subject-sets', { ...creds, project_id: projectId }),

  // Subjects by id — those not found (or not visible) come back apart.
  zooniverseLookupSubjects: (creds: ZooniverseCredentials, subjectIds: number[]) =>
    post<{ subjects: ZooniverseSubjectInfo[]; not_found: number[] }>(
      '/api/zooniverse/subjects/lookup', { ...creds, subject_ids: subjectIds },
    ),

  // One page of a subject set's subjects.
  zooniverseSubjectSetPage: (creds: ZooniverseCredentials, subjectSetId: number, page: number) =>
    post<{ subjects: ZooniverseSubjectInfo[]; page: number; page_count: number; count: number; page_size: number }>(
      '/api/zooniverse/subjects/page', { ...creds, subject_set_id: subjectSetId, page },
    ),

  zooniverseDownloadDefaults: () => req<{ output_dir: string }>('/api/zooniverse/download-defaults'),

  // Downloads the subject sets' images into outputDir (blank: the app's own
  // downloads folder), one folder per subject set — every event goes to
  // onEvent as the backend streams it. Aborting stops the download.
  zooniverseDownloadSubjectSets: (
    creds: ZooniverseCredentials, subjectSetIds: number[], outputDir: string, overwrite: boolean,
    onEvent: (event: DownloadEvent) => void, signal?: AbortSignal, subjects: SubjectLists = NO_SUBJECT_LISTS,
  ): Promise<void> =>
    streamNdjson<DownloadEvent>(
      '/api/zooniverse/download-subject-sets',
      {
        ...creds, subject_set_ids: subjectSetIds, output_dir: outputDir, overwrite,
        include_subjects: subjects.include, exclude_subjects: subjects.exclude,
      }, onEvent,
      'The connection to the download was lost before it finished.', signal,
    ),

  // Validates a subject set — compared with what an upload of `trapper`
  // would send, when given. Every event goes to onEvent as streamed. Blank
  // credentials: the saved ones.
  validateSubjectSet: (
    creds: ZooniverseCredentials, subjectSetId: number,
    trapper: { selection: TrapperSelection; criteria: UploadCriteria } | null,
    onEvent: (event: ValidationEvent) => void, signal?: AbortSignal,
  ): Promise<void> =>
    streamNdjson<ValidationEvent>(
      '/api/validation/subject-set',
      { ...creds, subject_set_id: subjectSetId, trapper: trapper && { url: trapper.selection.url, ...trapper } }, onEvent,
      'The validation stopped before it finished.', signal,
    ),

  // Rebuilds the subject set's metadata from the Trapper selection — or,
  // as a dry run, only reports what it would change. Every event goes to
  // onEvent as streamed; aborting stops it.
  updateMetadata: (
    creds: ZooniverseCredentials, subjectSetId: number, selection: TrapperSelection, dryRun: boolean,
    onEvent: (event: MetadataEvent) => void, signal?: AbortSignal, subjects: SubjectLists = NO_SUBJECT_LISTS,
  ): Promise<void> =>
    streamNdjson<MetadataEvent>(
      '/api/metadata/update',
      {
        ...creds, subject_set_id: subjectSetId, trapper: { url: selection.url, selection }, dry_run: dryRun,
        include_subjects: subjects.include, exclude_subjects: subjects.exclude,
      }, onEvent,
      'The metadata update stopped before it finished.', signal,
    ),

  zooniverseWorkflows: (creds: ZooniverseCredentials, projectId: number) =>
    post<{ results: ZooniverseWorkflow[] }>('/api/zooniverse/workflows', { ...creds, project_id: projectId }),

  // The workflow's latest classifications export, or null if it has none:
  // when it was requested, when its file was made (null if there is none —
  // not to be told from "state", which can stay "creating" with the file
  // there) and whether a request is pending.
  zooniverseWorkflowExport: (creds: ZooniverseCredentials, workflowId: number) =>
    post<{ export: WorkflowExport | null }>(
      '/api/zooniverse/workflow-export', { ...creds, workflow_id: workflowId },
    ),

  // Writes the workflow's classifications as a Trapper observations CSV —
  // into the settings' folder, classified by the settings' account — every event goes to onEvent as streamed; aborting stops it.
  exportClassifications: (
    creds: ZooniverseCredentials, workflowId: number, selection: TrapperSelection,
    options: { regenerate: boolean; saveZooAnnotations: boolean; saveRawExport: boolean },
    onEvent: (event: ExportEvent) => void, signal?: AbortSignal,
  ): Promise<void> =>
    streamNdjson<ExportEvent>(
      '/api/export/classifications',
      {
        ...creds, workflow_id: workflowId, trapper: { url: selection.url, selection },
        regenerate: options.regenerate, save_zoo_annotations: options.saveZooAnnotations,
        save_raw_export: options.saveRawExport,
      },
      onEvent, 'The export stopped before it finished.', signal,
    ),

  // Opens the settings' export folder — where the CSVs are — in the file manager.
  // An export's own folder, or — without a path — the export folder.
  openExportFolder: (path?: string) => post<{ ok: boolean; path: string }>('/api/export/open-folder', { path: path ?? null }),

  // Imports an export's CSVs into Trapper — only expert classifications,
  // as wildintel-tools did; approved only if asked. Blank credentials: the
  // saved ones. Every event goes to onEvent as streamed.
  importToTrapper: (
    trapperUrl: string, classificationProjectId: number, files: string[], approve: boolean,
    onEvent: (event: TrapperImportEvent) => void, signal?: AbortSignal,
  ): Promise<void> =>
    streamNdjson<TrapperImportEvent>(
      '/api/export/import',
      { url: trapperUrl, classification_project_id: classificationProjectId, files, approve }, onEvent,
      'The import stopped before it finished.', signal,
    ),

  getSettings: () => req<AppSettings>('/api/settings'),

  saveSettings: (settings: AppSettingsUpdate) =>
    req<AppSettings>('/api/settings', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(settings),
    }),

  setShowWelcome: (show: boolean) =>
    req<{ show_welcome: boolean }>('/api/settings/show-welcome', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ show }),
    }),

  /** Saves only the research project the wizard chooses by itself (null: none). */
  setDefaultResearchProject: (pk: number | null) =>
    req<{ default_research_project: number | null }>('/api/settings/default-research-project', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ pk }),
    }),

  backupUrl: (reports: boolean) => `/api/backup/download?reports=${reports}`,
  /** What a backup holds; nothing is written. */
  readBackup: (file: Blob) =>
    req<BackupContents>('/api/backup/read', { method: 'POST', headers: { 'Content-Type': 'application/zip' }, body: file }),
  restoreBackup: (file: Blob, replace: boolean) =>
    req<Restoration>(`/api/backup/restore?replace=${replace}`, { method: 'POST', headers: { 'Content-Type': 'application/zip' }, body: file }),

  // Deletes the log file and its rotated copies — logging goes on, into a new one.
  clearLog: () => req<{ deleted: number }>('/api/settings/log', { method: 'DELETE' }),

  // The settings files the user can switch to (the default settings.toml plus the
  // ones created with addConfig); each one's file itself is downloaded straight
  // from /api/settings/configs/<id>/download.
  configs: () => req<ConfigInfo[]>('/api/settings/configs'),
  addConfig: (name: string) => post<ConfigInfo[]>('/api/settings/configs', { name }),
  activateConfig: (id: string) => post<ConfigInfo[]>(`/api/settings/configs/${encodeURIComponent(id)}/activate`, {}),
  openConfigFolder: (id: string) => post<{ ok: boolean }>(`/api/settings/configs/${encodeURIComponent(id)}/open-folder`, {}),

  // The backend runs on the user's own machine, so it pops the OS's native
  // folder dialog and returns what was picked (null if cancelled).
  browseFolder: (title?: string) => post<{ path: string | null }>('/api/settings/browse-folder', { title: title ?? null }),

  // The reports the Utils tasks leave: what each run found and did.
  listReports: () => req<ReportSummary[]>('/api/reports'),
  getReport: (id: string) => req<Report>(`/api/reports/${encodeURIComponent(id)}`),
  deleteReport: (id: string) => req<{ status: string }>(`/api/reports/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  deleteOldReports: (days: number) => req<{ deleted: number }>(`/api/reports?older_than_days=${days}`, { method: 'DELETE' }),
  reportUrl: (id: string, format: 'csv' | 'json') => `/api/reports/${encodeURIComponent(id)}/download?format=${format}`,

  listSessions: () => req<SessionSummary[]>('/api/sessions'),

  // Saves the chosen images into this run's session — creating it when
  // taskId is undefined (the response carries the new task_id).
  saveSelection: (selection: Selection, taskId?: string) =>
    post<SessionSummary>('/api/sessions/selection', {
      task_id: taskId ?? null, source_type: isCamtrap(selection) ? 'camtrapdp' : 'trapper', selection,
    }),

  saveCriteria: (taskId: string, criteria: UploadCriteria) =>
    post<SessionSummary>('/api/sessions/criteria', { task_id: taskId, criteria }),

  saveDestination: (taskId: string, destination: ZooniverseDestination) =>
    post<SessionSummary>('/api/sessions/destination', { task_id: taskId, destination }),

  // The upload's whitelist (null: none) and blacklist of Trapper media ids.
  saveMediaLists: (taskId: string, include: number[] | null, exclude: number[]) =>
    post<SessionSummary>('/api/sessions/media-lists', { task_id: taskId, include, exclude }),

  discardSession: (taskId: string) =>
    req<{ status: string }>(`/api/sessions/${taskId}`, { method: 'DELETE' }),
}

export interface WorkflowExport {
  state: string | null
  pending: boolean
  updated_at: string | null
  file_date: string | null
}
