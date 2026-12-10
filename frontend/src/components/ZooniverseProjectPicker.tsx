// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { api } from '../api'
import type { ZooniverseCredentials } from '../api'
import PickTable, { LabelFrame, PickedTick } from './PickTable'
import ErrorText from './ErrorText'
import FieldLabel from './FieldLabel'
import { usePreferences } from '../lib/preferences'
import type { ZooniverseProject, ZooniverseSubjectSet } from '../types'

const inputClass = 'w-full px-3 py-2 text-sm rounded border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-800 text-zinc-900 dark:text-zinc-100 focus:outline-none focus:ring-1 focus:ring-blue-500 font-mono'
const labelClass = 'block text-sm font-semibold mb-1.5 text-zinc-700 dark:text-zinc-300'
const hintClass = 'text-xs text-zinc-500 dark:text-zinc-400 mt-1'
const btnOutline = 'px-4 py-2 text-sm border border-zinc-300 dark:border-zinc-600 text-zinc-700 dark:text-zinc-300 rounded hover:bg-zinc-100 dark:hover:bg-zinc-700 transition-colors disabled:opacity-50 flex items-center gap-2'

export function SmallSpinner() {
  return <div className="w-4 h-4 border border-zinc-500 border-t-zinc-200 rounded-full animate-spin" />
}

export function StepHeading({ n, children, description, done = false }: { n: number; children: ReactNode; description?: ReactNode; done?: boolean }) {
  return (
    <div className={`flex items-start gap-3 ${description ? 'mb-5' : 'mb-4'}`}>
      <span className="w-5 h-5 mt-0.5 rounded-full bg-zinc-200 dark:bg-zinc-700 text-xs flex items-center justify-center font-bold flex-shrink-0">{n}</span>
      <div className="flex-1 min-w-0">
        <h4 className="text-base font-semibold text-zinc-700 dark:text-zinc-300">{children}</h4>
        {description && <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-0.5">{description}</p>}
      </div>
      {done && (
        <svg role="img" aria-label="Done" className="w-6 h-6 text-emerald-600 dark:text-emerald-400 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.75}>
          <circle cx="12" cy="12" r="9" />
          <path strokeLinecap="round" strokeLinejoin="round" d="M8 12.5l2.7 2.7L16 9.5" />
        </svg>
      )}
    </div>
  )
}

export function Divider() {
  return <div className="border-t border-zinc-200 dark:border-zinc-700 mb-6" />
}

/** What the picker has so far — subjectSets.items once a project's are
 * loaded. */
export interface ZooniversePick {
  creds: ZooniverseCredentials
  /** The connection was tested and works. */
  connected: boolean
  projectId: number | null
  projectName: string | null
  subjectSets: { items: ZooniverseSubjectSet[]; loading: boolean; error: string | null }
}

type ConnStatus = 'idle' | 'testing' | 'ok' | 'error'

interface Props {
  /** Step 2's heading, e.g. "Subject sets" — none: no heading. */
  title?: string
  disabled?: boolean
  /** Load the chosen project's subject sets (the children then show once
   * there are some) — otherwise the children show as soon as a project is
   * chosen. */
  loadSubjectSets?: boolean
  /** Use the account saved in the configuration: no connection step, the
   * projects load as soon as the page opens. */
  useSavedConnection?: boolean
  /** The number the step takes (with the saved connection, the first). */
  stepNumber?: number
  /** Under the step's heading. */
  description?: ReactNode
  /** The step is complete: a tick shows at its right. */
  done?: boolean
  /** The project and what the children add are drawn inside a bordered box. */
  framed?: boolean
  onChange: (pick: ZooniversePick) => void
  /** Shown under the project once one is chosen — the subject set choice. */
  children?: ReactNode
}

/** Steps 1 and 2 of a Utils page: connect to Zooniverse (the saved account
 * pre-filled), then pick one of the user's projects, whose subject sets
 * are loaded for the page to choose from. */
export default function ZooniverseProjectPicker({ title, disabled = false, loadSubjectSets = true, useSavedConnection = false, stepNumber, description, done, framed = false, onChange, children }: Props) {
  const [form, setForm] = useState<ZooniverseCredentials>({ username: '', password: '' })
  const [hasSavedPassword, setHasSavedPassword] = useState(false)
  const [conn, setConn] = useState<{ status: ConnStatus; message: string }>({ status: 'idle', message: '' })
  const [projects, setProjects] = useState<ZooniverseProject[]>([])
  const [projectId, setProjectId] = useState('')
  const [subjectSets, setSubjectSets] = useState<ZooniversePick['subjectSets']>({ items: [], loading: false, error: null })
  const { defaultZooniverseProject } = usePreferences()

  // With the saved connection the credentials stay blank — the backend
  // falls back to the configuration's — and the projects load right away.
  useEffect(() => {
    if (!useSavedConnection) return
    let cancelled = false
    setConn({ status: 'testing', message: '' })
    api.zooniverseProjects({ username: '', password: '' })
      .then(({ results }) => {
        if (cancelled) return
        setProjects(results)
        setConn({ status: 'ok', message: '' })
        // The project of the settings, if the account still has it: the form starts with it chosen.
        if (defaultZooniverseProject && results.some((p) => p.id === defaultZooniverseProject)) void handleProjectChange(String(defaultZooniverseProject))
      })
      .catch((e) => {
        if (!cancelled) setConn({ status: 'error', message: e instanceof Error ? e.message : 'Could not load your Zooniverse projects.' })
      })
    return () => { cancelled = true }
  // eslint-disable-next-line react-hooks/exhaustive-deps -- once: the default is the starting point, not a lock
  }, [useSavedConnection])

  useEffect(() => {
    if (useSavedConnection) return
    api.zooniverseGetConfig()
      .then((config) => {
        setForm((f) => ({ ...f, username: config.user_name ?? f.username }))
        setHasSavedPassword(config.has_password)
      })
      .catch(() => {})
  }, [useSavedConnection])

  useEffect(() => {
    onChange({
      creds: form, connected: conn.status === 'ok', projectId: projectId ? Number(projectId) : null,
      projectName: projects.find((p) => String(p.id) === projectId)?.display_name ?? null, subjectSets,
    })
  }, [form, conn.status, projectId, projects, subjectSets, onChange])

  function setField(key: keyof ZooniverseCredentials, value: string) {
    setForm((f) => ({ ...f, [key]: value }))
    setConn({ status: 'idle', message: '' })
    setProjects([])
    setProjectId('')
    setSubjectSets({ items: [], loading: false, error: null })
  }

  const canTest = form.username !== '' && (form.password !== '' || hasSavedPassword)

  async function handleTestConnection() {
    setConn({ status: 'testing', message: '' })
    setProjects([])
    setProjectId('')
    setSubjectSets({ items: [], loading: false, error: null })
    try {
      const me = await api.zooniverseTestConnection(form)
      const { results } = await api.zooniverseProjects(form)
      setProjects(results)
      setHasSavedPassword(true) // saved by the backend on a successful test
      setConn({ status: 'ok', message: `Connected as ${me.login} — ${results.length} project(s).` })
    } catch (e) {
      setConn({ status: 'error', message: e instanceof Error ? e.message : 'Could not connect to Zooniverse.' })
    }
  }

  async function handleProjectChange(id: string) {
    setProjectId(id)
    setSubjectSets({ items: [], loading: Boolean(id) && loadSubjectSets, error: null })
    if (!id || !loadSubjectSets) return
    try {
      const { results } = await api.zooniverseSubjectSets(form, Number(id))
      setSubjectSets({ items: results, loading: false, error: null })
    } catch (e) {
      setSubjectSets({ items: [], loading: false, error: e instanceof Error ? e.message : 'Could not load them.' })
    }
  }

  const projectField = useSavedConnection
    ? (
      <fieldset disabled={disabled} className="min-w-0">
        {conn.status === 'testing' && <p className={`${hintClass} flex items-center gap-2`}><SmallSpinner /> Loading your projects…</p>}
        {conn.status === 'ok' && projects.length === 0 && <p className={hintClass}>No projects</p>}
        {projects.length > 0 && (
          <PickTable
            items={projects} keyOf={(p) => String(p.id)} selectedKey={projectId} onSelect={(p) => handleProjectChange(p ? String(p.id) : '')}
            defaultView="labels" defaultSort="Name"
            columns={[
              { label: 'Name', className: 'px-4 py-3 font-semibold text-zinc-900 dark:text-zinc-100', cell: (p) => p.display_name, sort: (p) => p.display_name },
              { label: 'Slug', className: 'px-4 py-3 font-mono text-xs text-zinc-600 dark:text-zinc-300', cell: (p) => p.slug, sort: (p) => p.slug },
            ]}
            searchText={(p) => `${p.display_name} ${p.slug}`} searchPlaceholder="Search your projects…" empty="No project matches."
            names={{ table: 'Zooniverse projects', search: 'Search Zooniverse projects', items: 'projects', pick: (p) => p.display_name, pickPlaceholder: 'Select a project…' }}
            optionLabel={(p) => `${p.display_name} (${p.slug})`}
            renderLabel={(p, picked, press) => (
              <LabelFrame picked={picked} name={p.display_name} onPress={press}>
                <span className="flex items-start justify-between gap-3">
                  <span>
                    <span className="block font-semibold text-zinc-900 dark:text-zinc-100">{p.display_name}</span>
                    <span className="block font-mono text-xs text-zinc-500 dark:text-zinc-400">{p.slug}</span>
                  </span>
                  {picked && <PickedTick />}
                </span>
              </LabelFrame>
            )}
          />
        )}
      </fieldset>
    )
    : (
      <select
        id="zoo-pick-project" className={inputClass} disabled={projects.length === 0 || disabled}
        value={projectId} onChange={(e) => handleProjectChange(e.target.value)}
      >
        <option value="">{projects.length === 0 ? 'No projects' : 'Select a project…'}</option>
        {projects.map((p) => <option key={p.id} value={String(p.id)}>{p.display_name} ({p.slug})</option>)}
      </select>
    )

  return (
    <>
      {!useSavedConnection && (
        <>
          <StepHeading n={1}>Connect to Zooniverse</StepHeading>
          <div className="grid grid-cols-2 gap-4 mb-4">
            <div>
              <label className={labelClass} htmlFor="zoo-pick-username">Username</label>
              <input
                id="zoo-pick-username" className={inputClass} disabled={disabled}
                value={form.username} onChange={(e) => setField('username', e.target.value)} autoComplete="username"
              />
            </div>
            <div>
              <label className={labelClass} htmlFor="zoo-pick-password">Password</label>
              <input
                id="zoo-pick-password" type="password" className={inputClass} placeholder="••••••••" disabled={disabled}
                value={form.password} onChange={(e) => setField('password', e.target.value)} autoComplete="current-password"
              />
              {hasSavedPassword && form.password === '' && <p className={hintClass}>Already saved — leave blank to reuse it.</p>}
            </div>
          </div>
          <div className="mb-6">
            <div className="flex justify-end">
              <button type="button" className={btnOutline} disabled={!canTest || conn.status === 'testing' || disabled} onClick={handleTestConnection}>
                {conn.status === 'testing' && <SmallSpinner />}
                {conn.status === 'testing' ? 'Testing…' : 'Test Connection'}
              </button>
            </div>
            {conn.status === 'ok' && <div className="mt-2 text-sm text-emerald-600 dark:text-emerald-400 text-right">{conn.message}</div>}
            {conn.status === 'error' && <ErrorText message={conn.message} className="mt-2 text-right" />}
          </div>
        </>
      )}

      {(conn.status === 'ok' || useSavedConnection) && (
        <>
          {!useSavedConnection && <Divider />}
          {title && <StepHeading n={stepNumber ?? 2} description={description} done={done}>{title}</StepHeading>}
          <div className={framed ? 'p-4 mb-6 rounded-lg border border-zinc-200 dark:border-zinc-700 [&>:last-child]:mb-0' : undefined}>
            <div className="mb-4">
              <FieldLabel htmlFor="zoo-pick-project" done={useSavedConnection && Boolean(projectId)}>{useSavedConnection ? 'Project' : 'Zooniverse project'}</FieldLabel>
              {projectField}
              {useSavedConnection && conn.status === 'error' && <ErrorText message={conn.message} className="mt-1" />}
            </div>
            {subjectSets.loading && <p className={hintClass}>Loading the project&rsquo;s subject sets…</p>}
            {subjectSets.error && <ErrorText message={subjectSets.error} />}
            {projectId && !loadSubjectSets && children}
            {projectId && loadSubjectSets && !subjectSets.loading && !subjectSets.error && (
              subjectSets.items.length === 0
                ? <p className="text-sm text-zinc-500 dark:text-zinc-400 mb-6">This project has no subject sets.</p>
                : children
            )}
          </div>
        </>
      )}
    </>
  )
}
