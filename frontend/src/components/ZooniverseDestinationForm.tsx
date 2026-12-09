// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import SectionHead from './SectionHead'
import { useEffect, useState } from 'react'
import { useExpert, usePreferences } from '../lib/preferences'
import { api } from '../api'
import type { ZooniverseCredentials } from '../api'
import PickTable, { LabelFrame, PickedTick } from './PickTable'
import ErrorText, { OPEN_SETTINGS_EVENT } from './ErrorText'
import { isCamtrap } from '../types'
import type { Selection, ZooniverseDestination, ZooniverseProject, ZooniverseSubjectSet } from '../types'

const inputClass = 'w-full px-3 py-2 text-sm rounded border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-800 text-zinc-900 dark:text-zinc-100 focus:outline-none focus:ring-1 focus:ring-blue-500 font-mono'
const hintClass = 'text-xs text-zinc-500 dark:text-zinc-400 mt-1'

const PILL = 'shrink-0 rounded-full border px-3 py-1 text-xs font-semibold'
const GREEN = `${PILL} border-emerald-500/50 bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-400`
const AMBER = `${PILL} border-amber-500/50 bg-amber-50 dark:bg-amber-950/30 text-amber-700 dark:text-amber-400`
const BLUE_LINK = 'shrink-0 rounded-full border border-blue-500/50 bg-blue-50 dark:bg-blue-950/40 px-3 py-1 text-xs font-semibold text-blue-700 dark:text-blue-300 no-underline hover:bg-blue-100 dark:hover:bg-blue-900/40'

const labCheck = <svg aria-hidden="true" viewBox="0 0 24 24" className="mr-1 inline h-3 w-3 fill-none stroke-current" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5" /></svg>

// The saved account: the requests leave the credentials blank, and the
// backend falls back to the settings'.
const BLANK: ZooniverseCredentials = { username: '', password: '' }

/** wildintel-tools' own subject set name for a collection:
 * {research project}_{its pk}_{collection}_{its pk}_{YYYY-MM}. A Camtrap DP
 * package's: {title}_{YYYY-MM}. */
export function defaultSubjectSetName(selection: Selection, now = new Date()): string {
  const month = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`
  if (isCamtrap(selection)) return `${selection.title}_${month}`
  const { research_project: rp, collection } = selection
  return `${rp.name}_${rp.pk}_${collection.name}_${collection.pk}_${month}`
}

type LoadStatus = 'loading' | 'ok' | 'error'

interface Props {
  selection: Selection
  /** A destination saved earlier — its project is chosen again once
   * connected, and its subject set name kept. */
  initial?: ZooniverseDestination
  /** The destination once a project is chosen and the name isn't blank,
   * null otherwise. */
  onDestinationChange: (destination: ZooniverseDestination | null) => void
  /** How many images the Filters step says will be uploaded, once counted. */
  expectedImages?: number | null
}

/** Picks where the images go, with the Zooniverse account saved in the
 * settings: one of the user's projects, and a subject set in it — by name, as wildintel-tools does: an
 * existing one with that name gets the new subjects, otherwise it's created. */
export default function ZooniverseDestinationForm({ selection, initial, onDestinationChange, expectedImages = null }: Props) {
  const { defaultZooniverseProject } = usePreferences()
  // In normal mode the name is the one the app builds: it is shown, not edited.
  const expert = useExpert()
  const [conn, setConn] = useState<{ status: LoadStatus; message: string }>({ status: 'loading', message: '' })
  const [projects, setProjects] = useState<ZooniverseProject[]>([])
  const [projectId, setProjectId] = useState('')
  const [subjectSets, setSubjectSets] = useState<{ items: ZooniverseSubjectSet[]; loading: boolean; error: string | null }>(
    { items: [], loading: false, error: null },
  )
  const [name, setName] = useState(initial?.subject_set_name ?? defaultSubjectSetName(selection))
  // A new subject set, by name — or one of the project's own, searched.
  const [mode, setMode] = useState<'new' | 'existing'>('new')
  const [search, setSearch] = useState('')
  const [existingId, setExistingId] = useState<number | null>(null)
  // The account the projects are listed with, said at the top.
  const [account, setAccount] = useState<string | null>(null)
  useEffect(() => {
    api.zooniverseGetConfig().then((c) => setAccount(c.user_name)).catch(() => {})
  }, [])

  async function loadSubjectSets(id: string) {
    setSubjectSets({ items: [], loading: Boolean(id), error: null })
    if (!id) return
    try {
      const { results } = await api.zooniverseSubjectSets(BLANK, Number(id))
      setSubjectSets({ items: results, loading: false, error: null })
    } catch (e) {
      setSubjectSets({ items: [], loading: false, error: e instanceof Error ? e.message : 'Could not load them.' })
    }
  }

  // The projects load as soon as the form opens; the one chosen before is
  // chosen again.
  useEffect(() => {
    let cancelled = false
    api.zooniverseProjects(BLANK)
      .then(({ results }) => {
        if (cancelled) return
        setProjects(results)
        setConn({ status: 'ok', message: '' })
        // the saved destination's project, else the default one
        const again = results.find((p) => p.id === (initial?.project.id ?? defaultZooniverseProject))
        if (again) {
          setProjectId(String(again.id))
          loadSubjectSets(String(again.id))
        }
      })
      .catch((e) => {
        if (!cancelled) setConn({ status: 'error', message: e instanceof Error ? e.message : 'Could not load your Zooniverse projects.' })
      })
    return () => { cancelled = true }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- once, when the form opens
  }, [])

  function handleProjectChange(id: string) {
    setReopened(false)
    setProjectId(id)
    setExistingId(null)
    loadSubjectSets(id)
  }

  const project = projects.find((p) => String(p.id) === projectId)
  const chosen = subjectSets.items.find((s) => s.id === existingId)
  // What the upload uses: a subject set is found by its name (see the
  // backend's upload_service) — an existing one's own, or the one typed.
  const trimmed = mode === 'existing' ? (chosen?.display_name ?? '') : name.trim()
  const existing = subjectSets.items.find((s) => s.display_name === trimmed)
  const query = search.trim().toLowerCase()
  const found = subjectSets.items.filter((s) => !query || s.display_name.toLowerCase().includes(query) || String(s.id).includes(query))

  useEffect(() => {
    onDestinationChange(project && trimmed
      ? { project: { id: project.id, name: project.display_name, slug: project.slug }, subject_set_name: trimmed }
      : null)
  }, [project, trimmed, onDestinationChange])

  // Once chosen, the project closes into its summary — until it is opened again.
  const [reopened, setReopened] = useState(false)
  const projectClosed = Boolean(project) && !reopened
  const images = expectedImages === null ? null : expectedImages.toLocaleString()

  return (
    <div className="space-y-5">
      <div className="inline-flex flex-wrap items-center gap-3 rounded-full border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900/60 px-5 py-2.5 text-sm text-zinc-500 dark:text-zinc-400">
        <span aria-hidden="true" className={`h-2.5 w-2.5 rounded-full ${conn.status === 'error' ? 'bg-red-500' : 'bg-emerald-500'}`} />
        <span>Zooniverse account: {account ? <strong className="font-mono text-zinc-900 dark:text-zinc-100">@{account}</strong> : <em>not set</em>}</span>
        <button type="button" className="font-semibold text-blue-600 dark:text-blue-400 hover:underline" onClick={() => window.dispatchEvent(new Event(OPEN_SETTINGS_EVENT))}>
          Settings ↗
        </button>
      </div>

      {/* ── Project ── */}
      <section aria-label="Project">
        <SectionHead
          n={1} title="Zooniverse project" done={Boolean(project)} description="Only the projects you own or collaborate on."
          summary={projectClosed ? <><strong className="font-semibold text-zinc-900 dark:text-zinc-100">{project!.display_name}</strong> <span className="font-mono text-xs text-zinc-500 dark:text-zinc-400">{project!.slug}</span></> : undefined}
          onEdit={() => setReopened(true)}
        />
        <div className={projectClosed ? 'hidden' : 'pl-11'}>
        {project && <p className="mb-3"><span className={GREEN}>{labCheck}Verified access</span></p>}
        {conn.status === 'loading' && (
          <p className="flex items-center gap-2 text-sm text-zinc-500 dark:text-zinc-400">
            <span role="status" aria-label="Loading" className="h-4 w-4 animate-spin rounded-full border border-zinc-400 border-t-transparent" /> Loading your projects…
          </p>
        )}
        {conn.status === 'ok' && projects.length === 0 && <p className="text-sm text-zinc-500 dark:text-zinc-400">No projects you can upload to</p>}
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
        {conn.status === 'error' && <ErrorText message={conn.message} className="mt-1" />}
        {project && (
          <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-100/60 dark:bg-zinc-950/40 px-5 py-3 font-mono text-sm text-zinc-500 dark:text-zinc-400">
            <span>
              Project ID: <strong className="text-zinc-900 dark:text-zinc-100">#{project.id}</strong>
              {' · '}
              {subjectSets.loading ? 'counting its subject sets…' : subjectSets.error ? '' : <><strong className="text-zinc-900 dark:text-zinc-100">{subjectSets.items.length}</strong> existing subject set{subjectSets.items.length === 1 ? '' : 's'}</>}
            </span>
            <a className={BLUE_LINK} href={`https://www.zooniverse.org/lab/${project.id}`} target="_blank" rel="noopener noreferrer">Open in Zooniverse Lab ↗</a>
          </div>
        )}
        </div>
      </section>

      {/* ── Subject set ── */}
      {project && (
        <section aria-label="Subject set choice">
          <SectionHead
            n={2} title="Subject set" done={Boolean(trimmed) && (mode === 'new' || Boolean(chosen))}
            description={<>Where the images go: a new subject set, or one that already exists{images ? <> — <span className="font-mono">{images} subjects</span> to upload</> : null}.</>}
          />
          <div className="pl-11">
          <div className="mb-4 grid grid-cols-1 gap-3 sm:grid-cols-2" role="radiogroup" aria-label="Subject set">
            {([
              ['new', 'New subject set', 'Create a fresh subject set for this upload.'],
              ['existing', 'Existing subject set', 'Append subjects to an existing set in this project.'],
            ] as const).map(([value, label, hint]) => (
              <label key={value} className={`flex cursor-pointer items-start gap-3 rounded-xl border-2 px-4 py-3 transition-colors ${mode === value ? 'border-blue-500 bg-blue-50 dark:bg-blue-950/40' : 'border-zinc-200 dark:border-zinc-800 hover:border-zinc-400 dark:hover:border-zinc-600'}`}>
                <input type="radio" name="subject-set-mode" aria-label={label} className="mt-1.5 h-4 w-4 accent-blue-600" checked={mode === value} onChange={() => setMode(value)} />
                <span>
                  <span className="block text-base font-semibold text-zinc-900 dark:text-zinc-100">{label}</span>
                  <span className="block text-sm text-zinc-500 dark:text-zinc-400">{hint}</span>
                </span>
              </label>
            ))}
          </div>

          {mode === 'new' && (
            <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-100/60 dark:bg-zinc-950/40 p-5">
              <label className="mb-2 block text-base font-semibold text-zinc-900 dark:text-zinc-100" htmlFor="zooniverse-subject-set">Subject set name</label>
              <div className="flex flex-wrap items-center gap-3">
                <input
                  id="zooniverse-subject-set" className="min-w-0 flex-1 basis-72 rounded-xl border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 px-4 py-3 font-mono text-sm font-semibold text-zinc-900 dark:text-zinc-100 outline-none focus:ring-1 focus:ring-blue-500"
                  value={name} onChange={(e) => setName(e.target.value)} readOnly={!expert}
                />
                {trimmed && !subjectSets.loading && !subjectSets.error && (
                  existing
                    ? <span className={AMBER}>Exists · Will add to it</span>
                    : <span className={GREEN}>{labCheck}Available · Will create new set</span>
                )}
              </div>
              {!trimmed && <p className="mt-3 text-sm text-red-600 dark:text-red-400">Give the subject set a name.</p>}
              {!expert && <p className={`${hintClass} mt-3`}>The name is built from the research project, the collection and the month. Switch to expert mode in the settings to choose it.</p>}
              {trimmed && subjectSets.loading && <p className={`${hintClass} mt-3`}>Checking the project's subject sets…</p>}
              {subjectSets.error && <ErrorText message={subjectSets.error} className="mt-3" />}
              {trimmed && !subjectSets.loading && !subjectSets.error && (
                <div className="mt-4 flex items-start gap-3 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white/60 dark:bg-zinc-900/60 px-5 py-4 text-sm leading-relaxed text-zinc-600 dark:text-zinc-300">
                  <svg aria-hidden="true" viewBox="0 0 24 24" className="mt-0.5 h-5 w-5 shrink-0 fill-none stroke-sky-500" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="9" /><path d="M12 11v5M12 8h.01" /></svg>
                  <p>
                    {existing
                      ? <>This subject set already exists ({existing.subjects_count.toLocaleString()} subjects) — the images will be added to it.</>
                      : <>A new subject set will be created with this name{images ? <> and populated with <strong className="text-zinc-900 dark:text-zinc-100">{images} subjects</strong></> : ''}.</>}
                    {' '}Remember to link it to an active workflow in the project&rsquo;s <strong className="text-zinc-900 dark:text-zinc-100">Zooniverse Lab</strong> so volunteers can classify it — this app does not modify workflows.
                  </p>
                </div>
              )}
            </div>
          )}

          {mode === 'existing' && (
            <div>
              {subjectSets.loading && <p className={hintClass}>Loading the project's subject sets…</p>}
              {subjectSets.error && <ErrorText message={subjectSets.error} />}
              {!subjectSets.loading && !subjectSets.error && subjectSets.items.length === 0 && (
                <p className="text-sm text-zinc-600 dark:text-zinc-300">This project has no subject sets yet — create a new one.</p>
              )}
              {subjectSets.items.length > 0 && (
                <>
                  <input
                    className={inputClass} placeholder="Search by name or id…" aria-label="Search subject sets"
                    value={search} onChange={(e) => setSearch(e.target.value)}
                  />
                  <ul className="mt-2 max-h-64 overflow-auto rounded border border-zinc-200 dark:border-zinc-700 divide-y divide-zinc-100 dark:divide-zinc-800" aria-label="Subject sets">
                    {found.map((set) => (
                      <li key={set.id}>
                        <button
                          type="button" onClick={() => setExistingId(set.id)} aria-pressed={set.id === existingId}
                          className={[
                            'w-full flex items-center gap-3 px-3 py-1.5 text-left text-sm transition-colors',
                            set.id === existingId
                              ? 'bg-blue-50 dark:bg-blue-950/40 text-blue-800 dark:text-blue-200'
                              : 'hover:bg-zinc-50 dark:hover:bg-zinc-800/50 text-zinc-800 dark:text-zinc-200',
                          ].join(' ')}
                        >
                          <span className="truncate">{set.display_name}</span>
                          <span className="ml-auto shrink-0 text-xs text-zinc-500 dark:text-zinc-400">
                            {set.subjects_count.toLocaleString()} subjects <span className="font-mono">#{set.id}</span>
                          </span>
                        </button>
                      </li>
                    ))}
                    {found.length === 0 && <li className="px-3 py-2 text-xs text-zinc-500 dark:text-zinc-400">No subject set matches.</li>}
                  </ul>
                  {chosen
                    ? (
                      <p className="text-sm text-amber-700 dark:text-amber-300 mt-2">
                        The images will be added to <strong>{chosen.display_name}</strong> ({chosen.subjects_count.toLocaleString()} subjects).
                      </p>
                    )
                    : <p className="text-sm text-red-600 dark:text-red-400 mt-2">Choose a subject set.</p>}
                </>
              )}
            </div>
          )}
          </div>
        </section>
      )}
    </div>
  )
}
