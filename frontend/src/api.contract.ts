// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
/**
 * #195 — what the backend answers is what the frontend expects. The OpenAPI of the backend (`openapi.json`) makes `api.generated.ts`; each line here
 * says that an answer of the backend can be used as the type the frontend has written by hand for it. When a route changes what it answers, the
 * generated type changes, the line stops compiling (`npm run build`, and CI), and the hand-written type — or the route — is the one to fix.
 */
import type { components } from './api.generated'
import type {
  AppSettings, BackupContents, CamtrapSelection, ClassificationProject, Collection, ConfigInfo, Deployment, NamedRef, PackageSummary, Report, ReportSummary,
  ResearchProject, Restoration, SessionSummary, TrapperSelection, UpdateCheck, UploadCriteria, ZooniverseDestination, ZooniverseProject, ZooniverseSubjectInfo,
  ZooniverseSubjectSet, ZooniverseWorkflow,
} from './types'

type Schemas = components['schemas']

/**
 * What the backend sends of a schema. The routes answer with `response_model_exclude_unset`, so a key that is optional is left out when it has no
 * value and never sent as `null`: the `| null` the OpenAPI says of it is dropped here. A key that is required keeps its `null`.
 */
type Sent<T> = T extends (infer Item)[] ? Sent<Item>[]
  : T extends object ? { [K in keyof T]: unknown extends T[K] ? T[K] : undefined extends T[K] ? Sent<NonNullable<T[K]>> | undefined : Sent<T[K]> }
  : T

/** `true` when what the backend answers (`Backend`) can be used as what the frontend expects (`Frontend`). */
type Answers<Backend, Frontend> = [Sent<Backend>] extends [Frontend] ? true : false

/** A type without some of its keys; unlike `Omit`, it keeps the index signature an answer with `extra="allow"` has. */
type Without<T, Keys extends string> = { [K in keyof T as K extends Keys ? never : K]: T[K] }

/** Fails to compile unless every entry is `true`. */
type AllTrue<T extends Record<string, true>> = T

export type Contract = AllTrue<{
  researchProject: Answers<Schemas['TrapperResearchProject'], ResearchProject>
  classificationProject: Answers<Schemas['TrapperClassificationProject'], ClassificationProject>
  collection: Answers<Schemas['TrapperCollection'], Collection>
  deployment: Answers<Schemas['TrapperDeployment'], Deployment>
  namedRef: Answers<Schemas['NamedRef'], NamedRef>
  trapperSelection: Answers<Schemas['TrapperSelection'], TrapperSelection>
  camtrapSelection: Answers<Schemas['CamtrapSelection'], CamtrapSelection>
  packageSummary: Answers<Schemas['PackageSummaryAnswer'], PackageSummary>
  uploadCriteria: Answers<Schemas['UploadCriteria'], UploadCriteria>
  zooniverseDestination: Answers<Schemas['ZooniverseDestination'], ZooniverseDestination>
  zooniverseProject: Answers<Schemas['ZooniverseProjectAnswer'], ZooniverseProject>
  zooniverseSubjectSet: Answers<Schemas['ZooniverseSubjectSetAnswer'], ZooniverseSubjectSet>
  zooniverseWorkflow: Answers<Schemas['ZooniverseWorkflowAnswer'], ZooniverseWorkflow>
  zooniverseSubject: Answers<Schemas['SubjectAnswer'], ZooniverseSubjectInfo>
  // What the wizard saved of each step is a free record for the backend (`dict`); the phase, the task and the source type are read from a file on disk, so they are
  // `str` there and not narrowed (an unknown one must not turn the list into a 500): what is checked is the rest of the session.
  session: Answers<Without<Schemas['ManifestAnswer'], 'selection' | 'criteria' | 'destination' | 'last_dry_run' | 'upload' | 'phase' | 'task' | 'source_type'>,
    Without<SessionSummary, 'selection' | 'criteria' | 'destination' | 'last_dry_run' | 'upload' | 'phase' | 'task' | 'source_type'>>
  updateCheck: Answers<Schemas['UpdateCheckAnswer'], UpdateCheck>
  configInfo: Answers<Schemas['ConfigInfoAnswer'], ConfigInfo>
  settings: Answers<Schemas['SettingsAnswer'], AppSettings>
  backupContents: Answers<Schemas['BackupContentsAnswer'], BackupContents>
  restoration: Answers<Schemas['RestoreAnswer'], Restoration>
  // The kind and the status of a report are read from the file it is kept in, so they are `str` for the backend; the parameters, the outputs and the entries are free records.
  reportSummary: Answers<Without<Schemas['ReportSummaryAnswer'], 'kind' | 'status'>, Without<ReportSummary, 'kind' | 'status'>>
  report: Answers<Without<Schemas['ReportAnswer'], 'kind' | 'status' | 'parameters' | 'outputs' | 'entries'>, Without<Report, 'kind' | 'status' | 'parameters' | 'outputs' | 'entries'>>
}>
