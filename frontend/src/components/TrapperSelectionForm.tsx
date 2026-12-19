// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { useExpert, usePreferences } from '../lib/preferences'
import { api } from '../api'
import type { TrapperCredentials } from '../api'
import Combobox from './Combobox'
import DeploymentPicker from './DeploymentPicker'
import type { PickableDeployment } from './DeploymentPicker'
import ErrorText from './ErrorText'
import SectionHead from './SectionHead'
import PickTable, { LabelFrame, PickedTick } from './PickTable'
import type { ClassificationProject, Collection, Deployment, ResearchProject, TrapperSelection } from '../types'

const inputClass = 'w-full px-3 py-2 text-sm rounded border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-800 text-zinc-900 dark:text-zinc-100 focus:outline-none focus:ring-1 focus:ring-blue-500 font-mono'
const labelClass = 'block text-sm font-semibold mb-1.5 text-zinc-700 dark:text-zinc-300'
const hintClass = 'text-xs text-zinc-500 dark:text-zinc-400 mt-1'

function SmallSpinner() {
  return <div className="w-4 h-4 border border-zinc-500 border-t-zinc-200 rounded-full animate-spin" />
}

function StepHeading({ n, children }: { n?: number; children: ReactNode }) {
  return (
    <h4 className="text-base font-semibold mb-4 text-zinc-700 dark:text-zinc-300 flex items-center gap-2">
      {n !== undefined && (
        <span className="w-5 h-5 rounded-full bg-zinc-200 dark:bg-zinc-700 text-xs flex items-center justify-center font-bold">{n}</span>
      )}
      {children}
    </h4>
  )
}

function Divider() {
  return <div className="border-t border-zinc-200 dark:border-zinc-700 mb-6" />
}

function day(iso?: string | null) {
  return iso ? iso.slice(0, 10) : '?'
}

type ConnStatus = 'idle' | 'testing' | 'ok' | 'error'

// The credentials the saved connection sends: all blank, so the backend's
// are the configuration's.
const BLANK: TrapperCredentials = { url: '', username: '', password: '' }

/** One level of the Trapper hierarchy: its options, the chosen one, and
 * whether it's still loading. */
interface Level<T> {
  items: T[]
  selected: string
  loading: boolean
  error: string | null
}

function emptyLevel<T>(): Level<T> {
  return { items: [], selected: '', loading: false, error: null }
}

interface Props {
  /** The full selection once at least one deployment is chosen, or null
   * whenever it stops being valid (an upstream choice changed). */
  onSelectionChange: (selection: TrapperSelection | null) => void
  /** Use the account saved in the configuration: no connection step, the
   * research projects load as soon as the form opens (and its steps aren't
   * numbered — the page around it has its own). */
  useSavedConnection?: boolean
  /** Number the parts (the default); off when the form sits inside a step that has its own number. */
  numbered?: boolean
  /** Under the classification project field. */
  classificationHint?: ReactNode
}

/** Connects to Trapper and walks it the same way wildintel-tools' own
 * "zooniverse wizard import" does: research project -> classification
 * project -> collection -> deployments (all or some). */
export default function TrapperSelectionForm({ onSelectionChange, useSavedConnection = false, numbered = true, classificationHint }: Props) {
  const [form, setForm] = useState<TrapperCredentials>({ url: '', username: '', password: '' })
  const [hasSavedPassword, setHasSavedPassword] = useState(false)
  const [conn, setConn] = useState<{ status: ConnStatus; message: string }>({ status: 'idle', message: '' })

  const [researchProjects, setResearchProjects] = useState<Level<ResearchProject>>(
    () => ({ ...emptyLevel<ResearchProject>(), loading: useSavedConnection }),
  )
  const [classificationProjects, setClassificationProjects] = useState<Level<ClassificationProject>>(emptyLevel)
  const [collections, setCollections] = useState<Level<Collection>>(emptyLevel)
  const [deployments, setDeployments] = useState<Level<Deployment>>(emptyLevel)
  // Chosen deployment pks — starts with every one of them chosen.
  const [chosenDeployments, setChosenDeployments] = useState<Set<number>>(new Set())

  // Prefill url/username (and whether a password is saved) from settings.toml
  // — the password itself never reaches the frontend: leaving the field
  // blank reuses it.
  useEffect(() => {
    api.trapperGetConfig()
      .then((config) => {
        setForm((f) => ({ ...f, url: config.base_url ?? f.url, username: config.user_name ?? f.username }))
        setHasSavedPassword(config.has_password)
      })
      .catch(() => {})
  }, [])

  // With the saved connection the credentials stay as the configuration's
  // (the requests leave them blank, the backend falls back) and the
  // research projects load right away.
  useEffect(() => {
    if (!useSavedConnection) return
    let cancelled = false
    setResearchProjects({ ...emptyLevel<ResearchProject>(), loading: true })
    api.trapperResearchProjects(BLANK)
      .then(({ results }) => { if (!cancelled) setResearchProjects({ ...emptyLevel<ResearchProject>(), items: results }) })
      .catch((e) => {
        if (!cancelled) setResearchProjects({ ...emptyLevel<ResearchProject>(), error: e instanceof Error ? e.message : 'Could not load the research projects.' })
      })
    return () => { cancelled = true }
  }, [useSavedConnection])

  // The research project is the one of the selector at the top of the page — the default one: it is chosen here once its list is
  // there, and again whenever it is changed there.
  const { defaultResearchProject, trapperConfigured } = usePreferences()
  useEffect(() => {
    if (!trapperConfigured || defaultResearchProject === null || researchProjects.selected === String(defaultResearchProject)) return
    if (!researchProjects.items.some((p) => p.pk === defaultResearchProject)) return
    handleResearchProjectChange(String(defaultResearchProject))
    // eslint-disable-next-line react-hooks/exhaustive-deps -- when the list or the default arrive or change
  }, [researchProjects.items, defaultResearchProject, trapperConfigured])

  // With the selector at the top there is nothing to ask here — unless its projects can't be listed.
  const askedAtTheTop = useSavedConnection && trapperConfigured && !researchProjects.error

  function resetBelow(level: 'connection' | 'research' | 'classification' | 'collection') {
    if (level === 'connection') setResearchProjects(emptyLevel)
    if (level === 'connection' || level === 'research') setClassificationProjects(emptyLevel)
    if (level !== 'collection') setCollections(emptyLevel)
    setDeployments(emptyLevel)
    setChosenDeployments(new Set())
  }

  function setField(key: keyof TrapperCredentials, value: string) {
    setForm((f) => ({ ...f, [key]: value }))
    setConn({ status: 'idle', message: '' })
    resetBelow('connection')
  }

  const creds = useSavedConnection ? BLANK : form
  const canTest = form.url !== '' && form.username !== '' && (form.password !== '' || hasSavedPassword)
  const isTesting = conn.status === 'testing'

  async function handleTestConnection() {
    setConn({ status: 'testing', message: '' })
    resetBelow('connection')
    try {
      const result = await api.trapperTestConnection(form)
      const { results } = await api.trapperResearchProjects(form)
      setResearchProjects({ ...emptyLevel<ResearchProject>(), items: results })
      setHasSavedPassword(true) // saved by the backend on a successful test
      setConn({ status: 'ok', message: `Connected — ${result.research_projects_count} research project(s) available.` })
    } catch (e) {
      setConn({ status: 'error', message: e instanceof Error ? e.message : 'Could not connect to Trapper.' })
    }
  }

  async function handleResearchProjectChange(pk: string) {
    setReopened(null)
    setResearchProjects((l) => ({ ...l, selected: pk }))
    resetBelow('research')
    if (!pk) return
    setClassificationProjects({ ...emptyLevel<ClassificationProject>(), loading: true })
    try {
      const { results } = await api.trapperClassificationProjects(creds, Number(pk))
      setClassificationProjects({ ...emptyLevel<ClassificationProject>(), items: results })
    } catch (e) {
      setClassificationProjects({ ...emptyLevel<ClassificationProject>(), error: e instanceof Error ? e.message : 'Could not load them.' })
    }
  }

  async function handleClassificationProjectChange(pk: string) {
    setReopened(null)
    setClassificationProjects((l) => ({ ...l, selected: pk }))
    resetBelow('classification')
    if (!pk) return
    setCollections({ ...emptyLevel<Collection>(), loading: true })
    try {
      const { results } = await api.trapperCollections(creds, Number(pk))
      setCollections({ ...emptyLevel<Collection>(), items: results })
    } catch (e) {
      setCollections({ ...emptyLevel<Collection>(), error: e instanceof Error ? e.message : 'Could not load them.' })
    }
  }

  async function handleCollectionChange(pk: string) {
    setReopened(null)
    setCollections((l) => ({ ...l, selected: pk }))
    resetBelow('collection')
    const collection = collections.items.find((c) => String(c.pk) === pk)
    if (!collection) return
    setDeployments({ ...emptyLevel<Deployment>(), loading: true })
    try {
      const { results } = await api.trapperDeployments(creds, Number(researchProjects.selected), collection.pk)
      setDeployments({ ...emptyLevel<Deployment>(), items: results })
      setChosenDeployments(new Set(results.map((d) => d.pk)))
    } catch (e) {
      setDeployments({ ...emptyLevel<Deployment>(), error: e instanceof Error ? e.message : 'Could not load them.' })
    }
  }

  const researchProject = researchProjects.items.find((p) => String(p.pk) === researchProjects.selected)
  const classificationProject = classificationProjects.items.find((p) => String(p.pk) === classificationProjects.selected)
  const collection = collections.items.find((c) => String(c.pk) === collections.selected)
  const allChosen = deployments.items.length > 0 && chosenDeployments.size === deployments.items.length
  const pickable: PickableDeployment[] = deployments.items.map((d) => ({
    key: String(d.pk), id: d.deployment_id, images: d.image_count, location: d.location_id,
    note: `${day(d.start_date)} → ${day(d.end_date)}`,
  }))
  const chosenKeys = new Set([...chosenDeployments].map(String))

  useEffect(() => {
    if (!researchProject || !classificationProject || !collection || chosenDeployments.size === 0) {
      onSelectionChange(null)
      return
    }
    onSelectionChange({
      url: form.url,
      research_project: { pk: researchProject.pk, name: researchProject.name },
      classification_project: { pk: classificationProject.pk, name: classificationProject.name },
      collection: { pk: collection.pk, name: collection.name },
      deployments: deployments.items
        .filter((d) => chosenDeployments.has(d.pk))
        .map((d) => ({ pk: d.pk, deployment_id: d.deployment_id, image_count: d.image_count })),
      all_deployments: allChosen,
    })
  }, [researchProject, classificationProject, collection, chosenDeployments, deployments.items, allChosen, form.url, onSelectionChange])

  // The number of each part: the connection comes first when there is one; the research project may be asked at the top of the page.
  const expert = useExpert()
  // A part that has its value and is followed by the next one closes into its summary — until it is opened again.
  const [reopened, setReopened] = useState<'research' | 'classification' | 'collection' | null>(null)
  const closed = {
    research: Boolean(researchProject) && reopened !== 'research',
    classification: Boolean(classificationProject) && reopened !== 'classification',
    // in normal mode no deployments are chosen after it: nothing follows
    collection: Boolean(collection) && expert && reopened !== 'collection',
  }
  const nResearch = useSavedConnection ? 1 : 2
  const nClassification = nResearch + (askedAtTheTop ? 0 : 1)
  const nCollection = nClassification + 1
  const nDeployments = nCollection + 1
  const num = (n: number) => (numbered ? n : undefined)
  // What a part's content is moved right by, to sit under the text of its head: there is no circle without a number.
  const indent = numbered ? 'pl-11' : ''

  return (
    <div>
      {!useSavedConnection && (
        <>
      {/* ── 1. Connection ── */}
        <StepHeading n={1}>Connect to Trapper</StepHeading>
  
        <div className="mb-4">
          <label className={labelClass} htmlFor="trapper-url">Trapper URL</label>
          <input
            id="trapper-url" className={inputClass} placeholder="https://trapper.example.com"
            value={form.url} onChange={(e) => setField('url', e.target.value)} autoComplete="url"
          />
        </div>
  
        <div className="grid grid-cols-2 gap-4 mb-4">
          <div>
            <label className={labelClass} htmlFor="trapper-username">Username</label>
            <input
              id="trapper-username" className={inputClass}
              value={form.username} onChange={(e) => setField('username', e.target.value)} autoComplete="username"
            />
          </div>
          <div>
            <label className={labelClass} htmlFor="trapper-password">Password</label>
            <input
              id="trapper-password" type="password" className={inputClass} placeholder="••••••••"
              value={form.password} onChange={(e) => setField('password', e.target.value)} autoComplete="current-password"
            />
            {hasSavedPassword && form.password === '' && (
              <p className={hintClass}>Already saved — leave blank to reuse it.</p>
            )}
          </div>
        </div>
  
        <div className="mb-6">
          <div className="flex justify-end">
            <button
              type="button" disabled={!canTest || isTesting} onClick={handleTestConnection}
              className={[
                'px-4 py-2 text-sm rounded border flex items-center gap-2 transition-colors',
                canTest && !isTesting
                  ? 'border-zinc-400 dark:border-zinc-500 text-zinc-700 dark:text-zinc-200 hover:border-blue-500 hover:text-blue-600 dark:hover:text-blue-400 cursor-pointer'
                  : 'border-zinc-300 dark:border-zinc-700 text-zinc-400 dark:text-zinc-600 cursor-not-allowed',
              ].join(' ')}
            >
              {isTesting && <SmallSpinner />}
              {isTesting ? 'Testing…' : 'Test Connection'}
            </button>
          </div>
          {conn.status === 'ok' && (
            <div className="flex items-center gap-1.5 mt-2 text-sm text-emerald-600 dark:text-emerald-400 justify-end">
              <svg className="w-4 h-4 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
              </svg>
              {conn.message}
            </div>
          )}
          {conn.status === 'error' && <ErrorText message={conn.message} className="mt-2 text-right" />}
        </div>
        </>
      )}

      {askedAtTheTop && researchProjects.selected === '' && !researchProjects.loading && (
        <p className="mb-6 text-sm text-amber-700 dark:text-amber-400">Choose the research project with the selector at the top of the page.</p>
      )}
      {/* ── 2. Research project ── */}
      {(conn.status === 'ok' || useSavedConnection) && !askedAtTheTop && (
        <>
          {!useSavedConnection && <Divider />}
          <div className="mb-6">
            <SectionHead n={num(nResearch)} title="Research project" done={Boolean(researchProject)} htmlFor="trapper-research-project" description="The Trapper project the images belong to; everything below is chosen inside it."
              summary={closed.research ? <span className="font-mono">{researchProject!.acronym && researchProject!.acronym !== researchProject!.name ? `${researchProject!.acronym} — ${researchProject!.name}` : researchProject!.name}</span> : undefined} onEdit={() => setReopened('research')} />
            <div className={closed.research ? 'hidden' : indent}>
            <Combobox
              id="trapper-research-project" disabled={researchProjects.items.length === 0} loading={researchProjects.loading}
              options={researchProjects.items.map((p) => ({ value: String(p.pk), label: p.acronym && p.acronym !== p.name ? `${p.acronym} — ${p.name}` : p.name }))}
              value={researchProjects.selected} onChange={handleResearchProjectChange}
              placeholder={
                researchProjects.loading ? 'Loading research projects…'
                  : researchProjects.items.length === 0 ? 'No research projects found' : 'Select a research project…'
              }
              clearLabel="Clear research project"
            />
            {researchProjects.error && <ErrorText message={researchProjects.error} className="mt-1" />}
            </div>
          </div>
        </>
      )}

      {/* ── 3. Classification project ── */}
      {researchProject && (
        <>
          {!useSavedConnection && <Divider />}
          <div className="mb-6">
            <SectionHead
              n={num(nClassification)} title="Classification project" done={Boolean(classificationProject)}
              description={<>The project of <strong className="font-mono text-zinc-700 dark:text-zinc-200">{researchProject!.acronym || researchProject!.name}</strong> in which the images were classified; the collections to choose from are its own.</>}
            summary={closed.classification ? <span className="font-mono">{classificationProject!.name}</span> : undefined} onEdit={() => setReopened('classification')} />
            <div className={closed.classification ? 'hidden' : indent}>
            {classificationProjects.loading && <p className={hintClass}>Loading classification projects…</p>}
            {!classificationProjects.loading && !classificationProjects.error && classificationProjects.items.length === 0 && <p className={hintClass}>No classification projects found</p>}
            {classificationProjects.items.length > 0 && (
              <PickTable
                items={classificationProjects.items} keyOf={(p) => String(p.pk)} selectedKey={classificationProjects.selected}
                onSelect={(p) => handleClassificationProjectChange(p ? String(p.pk) : '')} defaultView="labels" defaultSort="Name"
                columns={[
                  { label: 'Name', className: 'px-4 py-3 font-mono font-semibold text-zinc-900 dark:text-zinc-100', cell: (p) => p.name, sort: (p) => p.name },
                  { label: 'Status', cell: (p) => (p.is_active ? 'Active' : 'Inactive'), sort: (p) => (p.is_active ? 0 : 1) },
                ]}
                searchText={(p) => p.name} searchPlaceholder="Search classification projects…" empty="No classification project matches."
                names={{ table: 'Classification projects', search: 'Search classification projects', items: 'classification projects', pick: (p) => p.name, pickPlaceholder: 'Select a classification project…' }}
                optionLabel={(p) => `${p.name}${p.is_active ? '' : ' (inactive)'}`}
                renderLabel={(p, picked, press) => (
                  <LabelFrame picked={picked} name={p.name} onPress={press}>
                    <span className="flex items-start justify-between gap-3">
                      <span>
                        <span className="block font-mono font-semibold text-zinc-900 dark:text-zinc-100">{p.name}</span>
                        <span className="block text-xs text-zinc-500 dark:text-zinc-400">{p.is_active ? 'Active' : 'Inactive'}</span>
                      </span>
                      {picked && <PickedTick />}
                    </span>
                  </LabelFrame>
                )}
              />
            )}
            {classificationProjects.error && <ErrorText message={classificationProjects.error} className="mt-1" />}
            {classificationHint && <p className={hintClass}>{classificationHint}</p>}
            </div>
          </div>
        </>
      )}

      {/* ── 4. Collection ── */}
      {classificationProject && (
        <>
          {!useSavedConnection && <Divider />}
          <div className="mb-6">
            <SectionHead
              n={num(nCollection)} title="Collection" done={Boolean(collection)}
              description={<>The collection of <strong className="font-mono text-zinc-700 dark:text-zinc-200">{classificationProject!.name}</strong> whose images are used; its deployments are chosen next.</>}
            summary={closed.collection ? <span className="font-mono">{collection!.name}</span> : undefined} onEdit={() => setReopened('collection')} />
            <div className={closed.collection ? 'hidden' : indent}>
            {collections.loading && <p className={hintClass}>Loading collections…</p>}
            {!collections.loading && !collections.error && collections.items.length === 0 && <p className={hintClass}>No collections found</p>}
            {collections.items.length > 0 && (
              <PickTable
                items={collections.items} keyOf={(c) => String(c.pk)} selectedKey={collections.selected}
                onSelect={(c) => handleCollectionChange(c ? String(c.pk) : '')} defaultView="labels" defaultSort="Name"
                columns={[
                  { label: 'Name', className: 'px-4 py-3 font-mono font-semibold text-zinc-900 dark:text-zinc-100', cell: (c) => c.name, sort: (c) => c.name },
                  { label: 'Approved', className: 'px-4 py-3 font-mono', cell: (c) => `${(c.approved_count ?? 0).toLocaleString()} / ${(c.total_count ?? 0).toLocaleString()}`, sort: (c) => c.approved_count ?? 0 },
                  { label: 'Classified', className: 'px-4 py-3 font-mono', cell: (c) => (c.classified_count ?? 0).toLocaleString(), sort: (c) => c.classified_count ?? 0 },
                ]}
                searchText={(c) => c.name} searchPlaceholder="Search collections…" empty="No collection matches."
                names={{ table: 'Collections', search: 'Search collections', items: 'collections', pick: (c) => c.name, pickPlaceholder: 'Select a collection…' }}
                optionLabel={(c) => `${c.name} — ${c.approved_count}/${c.total_count} approved`}
                renderLabel={(c, picked, press) => (
                  <LabelFrame picked={picked} name={c.name} onPress={press}>
                    <span className="flex items-start justify-between gap-3">
                      <span>
                        <span className="block font-mono font-semibold text-zinc-900 dark:text-zinc-100">{c.name}</span>
                        <span className="block text-xs text-zinc-500 dark:text-zinc-400">{(c.approved_count ?? 0).toLocaleString()} / {(c.total_count ?? 0).toLocaleString()} approved</span>
                      </span>
                      {picked && <PickedTick />}
                    </span>
                  </LabelFrame>
                )}
              />
            )}
            {collections.error && <ErrorText message={collections.error} className="mt-1" />}
            </div>
          </div>
        </>
      )}

      {/* ── 5. Deployments ── */}
      {collection && (
        <>
          {!useSavedConnection && <Divider />}
          <DeploymentPicker
            n={num(nDeployments)} collectionName={collection.name} items={pickable} chosen={chosenKeys} onChange={(keys) => setChosenDeployments(new Set([...keys].map(Number)))}
            loading={deployments.loading} error={deployments.error}
            emptyMessage="None of this research project's deployments has images in this collection."
          />
        </>
      )}
    </div>
  )
}
