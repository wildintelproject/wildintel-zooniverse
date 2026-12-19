// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { api } from '../api'
import Combobox from '../components/Combobox'
import ErrorText from '../components/ErrorText'
import { PageTitle } from '../components/PageBar'
import BackButton from '../components/BackButton'
import { TRAIL_ICONS, usePageTrail } from '../components/Trail'
import WizardStep from '../components/WizardStep'
import { usePreferences } from '../lib/preferences'
import type { AppSettings, AppSettingsUpdate, Mode, ResearchProject, ZooniverseProject } from '../types'

const inputClass = 'w-full px-3 py-2 text-sm rounded border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-800 text-zinc-900 dark:text-zinc-100 focus:outline-none focus:ring-1 focus:ring-blue-500'
const btnPrimary = 'px-4 py-2 text-sm rounded bg-blue-600 text-white hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors'
const btnOutline = 'px-4 py-2 text-sm border border-zinc-300 dark:border-zinc-600 text-zinc-700 dark:text-zinc-300 rounded hover:bg-zinc-100 dark:hover:bg-zinc-700 transition-colors disabled:opacity-50'
const BOOK = <svg aria-hidden="true" viewBox="0 0 24 24" className="h-5 w-5 fill-none stroke-emerald-600 dark:stroke-emerald-400" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" /><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" /></svg>

const MODES: { value: Mode; title: string; text: string }[] = [
  { value: 'normal', title: 'Normal', text: 'The steps and the options most people need. Recommended to start with.' },
  { value: 'expert', title: 'Expert', text: 'Also the Filters step, the choice of deployments and the advanced options.' },
]

type Check = { kind: 'idle' } | { kind: 'testing' } | { kind: 'ok'; message: string } | { kind: 'error'; message: string }

function Field({ id, label, children }: { id: string; label: string; children: ReactNode }) {
  return (
    <div className="mb-4">
      <label htmlFor={id} className="mb-1.5 block text-sm font-semibold text-zinc-700 dark:text-zinc-300">{label}</label>
      {children}
    </div>
  )
}

function CheckResult({ check }: { check: Check }) {
  if (check.kind === 'ok') return <p role="status" className="mt-2 text-sm text-emerald-700 dark:text-emerald-400">{check.message}</p>
  if (check.kind === 'error') return <ErrorText message={check.message} className="mt-2" />
  return null
}

const message = (e: unknown, fallback: string) => (e instanceof Error ? e.message : fallback)
const projectLabel = (p: ResearchProject) => (p.acronym && p.acronym !== p.name ? `${p.acronym} — ${p.name}` : p.name)

/** What the saved settings are, to be sent back with what the wizard changes (a blank password keeps the saved one). */
function updateOf(s: AppSettings): AppSettingsUpdate {
  const { has_password: _t, ...trapper } = s.TRAPPER
  const { has_password: _z, ...zooniverse } = s.ZOONIVERSE
  const { log_file: _f, log_level_override: _o, ...general } = s.GENERAL
  return {
    GENERAL: general,
    TRAPPER: { ...trapper, base_url: trapper.base_url ?? null, user_name: trapper.user_name ?? null, default_research_project: trapper.default_research_project ?? null, user_password: '' },
    ZOONIVERSE: {
      ...zooniverse, user_name: zooniverse.user_name ?? null, default_project: zooniverse.default_project ?? null, default_workflow: zooniverse.default_workflow ?? null,
      export_output_dir: zooniverse.export_output_dir ?? null, user_password: '',
    },
    SEQUENCES: s.SEQUENCES,
  }
}

/** The initial setup: a guide that asks, step by step, for the way of working, the Trapper and Zooniverse accounts and the
 * projects chosen by default; then says what it is going to save, and saves it. */
export default function SetupWizardPage({ onDone, onSkip, onBack }: {
  /** The settings were saved. */
  onDone: () => void
  /** Leaves it for now (the first time the app starts). */
  onSkip?: () => void
  /** Goes back to where it was opened from. */
  onBack?: () => void
}) {
  usePageTrail({ title: 'Initial setup', parents: onBack ? ['Utilities'] : [], icon: TRAIL_ICONS.setup })
  const { reload } = usePreferences()
  const [saved, setSaved] = useState<AppSettings | null>(null)
  const [step, setStep] = useState(1)
  const [mode, setMode] = useState<Mode>('normal')
  const [trapper, setTrapper] = useState({ url: '', username: '', password: '' })
  const [trapperCheck, setTrapperCheck] = useState<Check>({ kind: 'idle' })
  const [zoo, setZoo] = useState({ username: '', password: '' })
  const [zooCheck, setZooCheck] = useState<Check>({ kind: 'idle' })
  const [researchProjects, setResearchProjects] = useState<{ items: ResearchProject[]; loading: boolean }>({ items: [], loading: false })
  const [zooProjects, setZooProjects] = useState<{ items: ZooniverseProject[]; loading: boolean }>({ items: [], loading: false })
  const [researchProject, setResearchProject] = useState('')
  const [zooProject, setZooProject] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // What is already saved is the start: a second run changes it, it doesn't begin again.
  useEffect(() => {
    api.getSettings().then((s) => {
      setSaved(s)
      setMode(s.GENERAL.mode)
      setTrapper((t) => ({ ...t, url: s.TRAPPER.base_url ?? '', username: s.TRAPPER.user_name ?? '' }))
      setZoo((z) => ({ ...z, username: s.ZOONIVERSE.user_name ?? '' }))
      setResearchProject(s.TRAPPER.default_research_project ? String(s.TRAPPER.default_research_project) : '')
      setZooProject(s.ZOONIVERSE.default_project ? String(s.ZOONIVERSE.default_project) : '')
    }).catch(() => {})
  }, [])

  const trapperAsked = trapper.url.trim() !== '' && trapper.username.trim() !== ''
  const trapperKept = trapperAsked && trapper.password === '' && Boolean(saved?.TRAPPER.has_password)
  const zooAsked = zoo.username.trim() !== ''
  const zooKept = zooAsked && zoo.password === '' && Boolean(saved?.ZOONIVERSE.has_password)
  const trapperUsable = trapperCheck.kind === 'ok'
  const zooUsable = zooCheck.kind === 'ok'

  async function testTrapper() {
    setTrapperCheck({ kind: 'testing' })
    try {
      const r = await api.trapperTestConnection({ url: trapper.url.trim(), username: trapper.username.trim(), password: trapper.password }, false)
      const n = r.research_projects_count
      setTrapperCheck({ kind: 'ok', message: `Connected — ${n} research project${n === 1 ? '' : 's'} visible.` })
    } catch (e) {
      setTrapperCheck({ kind: 'error', message: message(e, 'Could not connect.') })
    }
  }

  async function testZooniverse() {
    setZooCheck({ kind: 'testing' })
    try {
      const r = await api.zooniverseTestConnection({ username: zoo.username.trim(), password: zoo.password }, false)
      setZooCheck({ kind: 'ok', message: `Connected as ${r.display_name || r.login}.` })
    } catch (e) {
      setZooCheck({ kind: 'error', message: message(e, 'Could not connect.') })
    }
  }

  // The projects to choose a default from, listed with the accounts just checked.
  useEffect(() => {
    if (step !== 4) return
    let cancelled = false
    if (trapperUsable) {
      setResearchProjects({ items: [], loading: true })
      api.trapperResearchProjects({ url: trapper.url.trim(), username: trapper.username.trim(), password: trapper.password })
        .then((r) => { if (!cancelled) setResearchProjects({ items: r.results, loading: false }) })
        .catch(() => { if (!cancelled) setResearchProjects({ items: [], loading: false }) })
    }
    if (zooUsable) {
      setZooProjects({ items: [], loading: true })
      api.zooniverseProjects({ username: zoo.username.trim(), password: zoo.password })
        .then((r) => { if (!cancelled) setZooProjects({ items: r.results, loading: false }) })
        .catch(() => { if (!cancelled) setZooProjects({ items: [], loading: false }) })
    }
    return () => { cancelled = true }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- once, on reaching the step
  }, [step])

  const researchName = researchProjects.items.find((p) => String(p.pk) === researchProject)
  const zooName = zooProjects.items.find((p) => String(p.id) === zooProject)
  const plan: [string, ReactNode][] = [
    ['Way of working', MODES.find((m) => m.value === mode)!.title],
    ['Trapper', trapperUsable ? `${trapper.username.trim()} at ${trapper.url.trim()}` : trapperKept ? 'Kept as it is' : 'Not set'],
    ['Zooniverse', zooUsable ? zoo.username.trim() : zooKept ? 'Kept as it is' : 'Not set'],
    ['Default research project', researchName ? projectLabel(researchName) : researchProject ? 'Kept as it is' : 'None — it is chosen each time'],
    ['Default Zooniverse project', zooName ? zooName.display_name : zooProject ? 'Kept as it is' : 'None — it is chosen each time'],
  ]

  async function save() {
    setSaving(true)
    setError(null)
    try {
      const current = await api.getSettings()
      const update = updateOf(current)
      update.GENERAL.mode = mode
      if (trapperUsable) {
        update.TRAPPER.base_url = trapper.url.trim()
        update.TRAPPER.user_name = trapper.username.trim()
        update.TRAPPER.user_password = trapper.password
      }
      if (zooUsable) {
        update.ZOONIVERSE.user_name = zoo.username.trim()
        update.ZOONIVERSE.user_password = zoo.password
      }
      update.TRAPPER.default_research_project = Number(researchProject) || null
      update.ZOONIVERSE.default_project = Number(zooProject) || null
      await api.saveSettings(update)
      reload?.()
      onDone()
    } catch (e) {
      setError(message(e, 'The settings could not be saved.'))
    } finally {
      setSaving(false)
    }
  }

  const status = (n: number) => (step === n ? 'open' : step > n ? 'done' : 'locked')
  const edit = (n: number) => () => setStep(n)
  const back = (to: number) => <BackButton onClick={() => setStep(to)} />

  return (
    <div>
      <PageTitle title="Initial setup" description="Set the application up: the accounts it works with, and how you want to work." />

      <WizardStep n={1} title="How do you want to work?" status={status(1)} canEdit onEdit={edit(1)}
                  summary={MODES.find((m) => m.value === mode)!.title} description="You can change it later in Settings.">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2" role="radiogroup" aria-label="Way of working">
          {MODES.map((m) => (
            <button key={m.value} type="button" role="radio" aria-checked={mode === m.value} onClick={() => setMode(m.value)}
                    className={`rounded-xl border p-4 text-left transition-colors ${mode === m.value ? 'border-blue-500 bg-blue-50 dark:bg-blue-950/40' : 'border-zinc-300 dark:border-zinc-700 hover:bg-zinc-100 dark:hover:bg-zinc-800'}`}>
              <strong className="block text-sm text-zinc-900 dark:text-zinc-100">{m.title}</strong>
              <span className="text-sm text-zinc-500 dark:text-zinc-400">{m.text}</span>
            </button>
          ))}
        </div>
        <div className="mt-6 flex justify-between">
          {onSkip ? <button type="button" className={btnOutline} onClick={onSkip}>Skip for now</button> : onBack ? <BackButton onClick={onBack} /> : <span />}
          <button type="button" className={btnPrimary} onClick={() => setStep(2)}>Next</button>
        </div>
      </WizardStep>

      <WizardStep n={2} title="Trapper account" status={status(2)} canEdit={step > 2} onEdit={edit(2)}
                  summary={trapperUsable ? `${trapper.username.trim()} at ${trapper.url.trim()}` : trapperKept ? 'Kept as it is' : 'Not set'}
                  description="The Trapper instance the images are taken from. Leave it blank if you only work with Camtrap DP packages.">
        <Field id="setup-trapper-url" label="URL">
          <input id="setup-trapper-url" aria-label="Trapper URL" className={`${inputClass} font-mono`} placeholder="https://trapper.example.org" value={trapper.url}
                 onChange={(e) => { setTrapper({ ...trapper, url: e.target.value }); setTrapperCheck({ kind: 'idle' }) }} />
        </Field>
        <Field id="setup-trapper-user" label="Username">
          <input id="setup-trapper-user" aria-label="Trapper username" className={inputClass} autoComplete="off" value={trapper.username}
                 onChange={(e) => { setTrapper({ ...trapper, username: e.target.value }); setTrapperCheck({ kind: 'idle' }) }} />
        </Field>
        <Field id="setup-trapper-password" label="Password">
          <input id="setup-trapper-password" aria-label="Trapper password" type="password" className={inputClass} autoComplete="new-password" value={trapper.password}
                 placeholder={saved?.TRAPPER.has_password ? '•••••••• (saved — leave blank to keep it)' : ''}
                 onChange={(e) => { setTrapper({ ...trapper, password: e.target.value }); setTrapperCheck({ kind: 'idle' }) }} />
        </Field>
        <div>
          <button type="button" className={btnOutline} aria-label="Test the Trapper connection" disabled={!trapperAsked || trapperCheck.kind === 'testing'} onClick={() => void testTrapper()}>
            {trapperCheck.kind === 'testing' ? 'Testing…' : 'Test connection'}
          </button>
          <CheckResult check={trapperCheck} />
        </div>
        <div className="mt-6 flex justify-between">
          {back(1)}
          <button type="button" className={btnPrimary} disabled={trapperAsked && !trapperUsable && !trapperKept} onClick={() => setStep(3)}>
            {trapperUsable || trapperKept ? 'Next' : 'Skip'}
          </button>
        </div>
      </WizardStep>

      <WizardStep n={3} title="Zooniverse account" status={status(3)} canEdit={step > 3} onEdit={edit(3)}
                  summary={zooUsable ? zoo.username.trim() : zooKept ? 'Kept as it is' : 'Not set'}
                  description="The Zooniverse account the images are uploaded with, and the classifications are retrieved from.">
        <Field id="setup-zoo-user" label="Username">
          <input id="setup-zoo-user" aria-label="Zooniverse username" className={inputClass} autoComplete="off" value={zoo.username}
                 onChange={(e) => { setZoo({ ...zoo, username: e.target.value }); setZooCheck({ kind: 'idle' }) }} />
        </Field>
        <Field id="setup-zoo-password" label="Password">
          <input id="setup-zoo-password" aria-label="Zooniverse password" type="password" className={inputClass} autoComplete="new-password" value={zoo.password}
                 placeholder={saved?.ZOONIVERSE.has_password ? '•••••••• (saved — leave blank to keep it)' : ''}
                 onChange={(e) => { setZoo({ ...zoo, password: e.target.value }); setZooCheck({ kind: 'idle' }) }} />
        </Field>
        <div>
          <button type="button" className={btnOutline} aria-label="Test the Zooniverse connection" disabled={!zooAsked || zooCheck.kind === 'testing'} onClick={() => void testZooniverse()}>
            {zooCheck.kind === 'testing' ? 'Testing…' : 'Test connection'}
          </button>
          <CheckResult check={zooCheck} />
        </div>
        <div className="mt-6 flex justify-between">
          {back(2)}
          <button type="button" className={btnPrimary} disabled={zooAsked && !zooUsable && !zooKept} onClick={() => setStep(trapperUsable || zooUsable ? 4 : 5)}>
            {zooUsable || zooKept ? 'Next' : 'Skip'}
          </button>
        </div>
      </WizardStep>

      <WizardStep n={4} title="Default projects" status={status(4)} canEdit={step > 4} onEdit={edit(4)}
                  summary={`${researchName ? projectLabel(researchName) : 'No research project'} · ${zooName ? zooName.display_name : 'no Zooniverse project'}`}
                  description="The projects the wizard chooses by itself. Optional: you can pick another each time.">
        {trapperUsable && (
          <Field id="setup-research-project" label="Research project">
            <Combobox id="setup-research-project" loading={researchProjects.loading} disabled={researchProjects.items.length === 0}
                      options={researchProjects.items.map((p) => ({ value: String(p.pk), label: projectLabel(p) }))}
                      value={researchProject} onChange={setResearchProject} placeholder="Select a research project…" clearLabel="Clear research project" />
          </Field>
        )}
        {zooUsable && (
          <Field id="setup-zoo-project" label="Zooniverse project">
            <Combobox id="setup-zoo-project" loading={zooProjects.loading} disabled={zooProjects.items.length === 0}
                      options={zooProjects.items.map((p) => ({ value: String(p.id), label: p.display_name }))}
                      value={zooProject} onChange={setZooProject} placeholder="Select a Zooniverse project…" clearLabel="Clear Zooniverse project" />
          </Field>
        )}
        {!trapperUsable && !zooUsable && <p className="text-sm text-zinc-500 dark:text-zinc-400">Test an account in the steps before to choose its default project.</p>}
        <div className="mt-6 flex justify-between">
          {back(3)}
          <button type="button" className={btnPrimary} onClick={() => setStep(5)}>Next</button>
        </div>
      </WizardStep>

      <WizardStep n={5} title="Review and save" status={status(5)} canEdit={false} onEdit={() => {}} description="Check what is going to be saved. Nothing is saved until you confirm.">
        <div className="space-y-4">
          <section aria-label="What is going to be done" className="rounded-2xl border border-zinc-200 dark:border-zinc-700 bg-zinc-50/60 dark:bg-zinc-800/30 p-5">
            <h6 className="mb-4 flex items-center gap-2 border-b border-zinc-200 dark:border-zinc-700 pb-3 text-sm font-bold uppercase tracking-wide text-zinc-800 dark:text-zinc-100">{BOOK}What is going to be done</h6>
            <table aria-label="Plan" className="w-full text-sm">
              <tbody>
                {plan.map(([label, value]) => (
                  <tr key={label} className="border-b border-zinc-200 dark:border-zinc-700 last:border-b-0">
                    <th scope="row" className="w-1/3 py-2 pr-4 text-left align-top font-medium text-zinc-500 dark:text-zinc-400">{label}</th>
                    <td className="py-2 text-zinc-900 dark:text-zinc-100">{value}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="mt-3 text-xs text-zinc-500 dark:text-zinc-400">Passwords are kept on this computer, in the settings file. Everything can be changed later in Settings.</p>
          </section>
          {error && <ErrorText message={error} />}
          <div className="flex justify-between">
            {back(trapperUsable || zooUsable ? 4 : 3)}
            <button type="button" className={btnPrimary} disabled={saving} onClick={() => void save()}>{saving ? 'Saving…' : 'Save the setup'}</button>
          </div>
        </div>
      </WizardStep>
    </div>
  )
}
