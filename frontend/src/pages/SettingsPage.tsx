// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import BackupPanel from '../components/BackupPanel'
import Notice from '../components/Notice'
import ReportsDashboardPage from './ReportsDashboardPage'
import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { api } from '../api'
import { DOCS_URL } from '../components/Navbar'
import type { AppSettings, AppSettingsUpdate, ConfigInfo, LogLevel, UpdateCheck } from '../types'

const hintClass = 'text-xs text-zinc-500 dark:text-zinc-400'
const REPO_URL = 'https://github.com/wildintelproject/wildintel-zooniverse'
const btnPrimary = 'px-6 py-2.5 text-sm bg-blue-600 text-white rounded-xl hover:bg-blue-700 transition-colors disabled:opacity-40 disabled:cursor-not-allowed'

/** The same limits the backend enforces (config.py). */
const LIMITS = {
  workers: { min: 1, max: 32 },
  attempts: { min: 1, max: 20 },
  delay: { min: 0, max: 3600 },
  positive: { min: 1, max: Number.MAX_SAFE_INTEGER },
  fileSizeMb: { min: 0.01, max: 1000, decimal: true },
  importTimeout: { min: 30, max: 7200 },
}

type Limits = { min: number; max: number; decimal?: boolean }

// ── Icons (24×24, stroke — lucide's shapes) ─────────────────────────────

function Icon({ children }: { children: ReactNode }) {
  return (
    <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {children}
    </svg>
  )
}

const CameraIcon = () => (
  <Icon>
    <path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3z" />
    <circle cx="12" cy="13" r="3" />
  </Icon>
)
const GlobeIcon = () => (
  <Icon>
    <circle cx="12" cy="12" r="10" />
    <path d="M2 12h20" />
    <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z" />
  </Icon>
)
const LayersIcon = () => (
  <Icon>
    <path d="m12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83Z" />
    <path d="m22 17.65-9.17 4.16a2 2 0 0 1-1.66 0L2 17.65" />
    <path d="m22 12.65-9.17 4.16a2 2 0 0 1-1.66 0L2 12.65" />
  </Icon>
)
const SlidersIcon = () => (
  <Icon>
    <path d="M4 21v-7" /><path d="M4 10V3" /><path d="M12 21v-9" /><path d="M12 8V3" />
    <path d="M20 21v-5" /><path d="M20 12V3" /><path d="M2 14h4" /><path d="M10 8h4" /><path d="M18 16h4" />
  </Icon>
)
const FileIcon = () => (
  <Icon>
    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
    <path d="M14 2v6h6" />
    <path d="M16 13H8" /><path d="M16 17H8" />
  </Icon>
)
const FolderIcon = () => (
  <Icon>
    <path d="m6 14 1.5-2.9A2 2 0 0 1 9.24 10H20a2 2 0 0 1 1.94 2.5l-1.54 6a2 2 0 0 1-1.95 1.5H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h3.9a2 2 0 0 1 1.69.9l.81 1.2a2 2 0 0 0 1.67.9H18a2 2 0 0 1 2 2v2" />
  </Icon>
)
const DownloadIcon = () => (
  <Icon>
    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
    <path d="m7 10 5 5 5-5" /><path d="M12 15V3" />
  </Icon>
)
const ReportsIcon = () => (
  <Icon>
    <rect width="8" height="4" x="8" y="2" rx="1" />
    <path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2" />
    <path d="M12 11h4" /><path d="M12 16h4" /><path d="M8 11h.01" /><path d="M8 16h.01" />
  </Icon>
)
const BackIcon = () => (
  <Icon>
    <path d="M19 12H5" />
    <path d="m12 19-7-7 7-7" />
  </Icon>
)

// ── The form's own state ────────────────────────────────────────────────

/** Every field as typed — numbers can be briefly empty or invalid. */
interface Draft {
  /** Expert mode: every option is shown. */
  expert: boolean
  showWelcome: boolean
  logLevel: LogLevel
  trapperUrl: string
  trapperUser: string
  trapperPassword: string
  /** A pk, or blank: none. */
  defaultResearchProject: string
  downloadWorkers: string
  downloadAttempts: string
  downloadDelay: string
  zooUser: string
  zooPassword: string
  /** An id, or blank: none. */
  defaultZooniverseProject: string
  defaultZooniverseWorkflow: string
  uploadWorkers: string
  uploadAttempts: string
  uploadDelay: string
  exportClassifiedBy: string
  exportMaxSizeMb: string
  exportImportTimeout: string
  exportOutputDir: string
  maxInterval: string
  imagesPerSequence: string
  onlyClassified: boolean
  removeHumans: boolean
  removeVehicles: boolean
  collapseEmpty: boolean
}

type NumberKey = { [K in keyof Draft]: Draft[K] extends string ? K : never }[keyof Draft]
type BoolKey = { [K in keyof Draft]: Draft[K] extends boolean ? K : never }[keyof Draft]

function toDraft(s: AppSettings): Draft {
  return {
    expert: s.GENERAL.mode === 'expert',
    logLevel: s.GENERAL.log_level,
    showWelcome: s.GENERAL.show_welcome,
    trapperUrl: s.TRAPPER.base_url ?? '',
    trapperUser: s.TRAPPER.user_name ?? '',
    trapperPassword: '',
    defaultResearchProject: String(s.TRAPPER.default_research_project ?? ''),
    downloadWorkers: String(s.TRAPPER.download_workers),
    downloadAttempts: String(s.TRAPPER.download_attempts),
    downloadDelay: String(s.TRAPPER.download_retry_delay),
    zooUser: s.ZOONIVERSE.user_name ?? '',
    zooPassword: '',
    defaultZooniverseProject: String(s.ZOONIVERSE.default_project ?? ''),
    defaultZooniverseWorkflow: String(s.ZOONIVERSE.default_workflow ?? ''),
    uploadWorkers: String(s.ZOONIVERSE.upload_workers),
    uploadAttempts: String(s.ZOONIVERSE.upload_attempts),
    uploadDelay: String(s.ZOONIVERSE.upload_retry_delay),
    exportClassifiedBy: s.ZOONIVERSE.export_classified_by,
    exportMaxSizeMb: String(s.ZOONIVERSE.export_max_file_size_mb),
    exportImportTimeout: String(s.ZOONIVERSE.export_import_timeout),
    exportOutputDir: s.ZOONIVERSE.export_output_dir ?? '',
    maxInterval: String(s.SEQUENCES.max_interval),
    imagesPerSequence: String(s.SEQUENCES.images_per_sequence),
    onlyClassified: s.SEQUENCES.only_classified,
    removeHumans: s.SEQUENCES.remove_middle_humans,
    removeVehicles: s.SEQUENCES.remove_middle_vehicles,
    collapseEmpty: s.SEQUENCES.collapse_empty_sequences,
  }
}

function numberIn(value: string, { min, max, decimal }: Limits): number | null {
  const pattern = decimal ? /^\d+(\.\d+)?$/ : /^\d+$/
  return pattern.test(value.trim()) && Number(value) >= min && Number(value) <= max ? Number(value) : null
}

/** Each numeric field's limits, by the section it's on. */
const NUMBER_FIELDS: Record<SectionId, [NumberKey, Limits][]> = {
  general: [],
  config: [],
  backup: [],
  reports: [],
  trapper: [['downloadWorkers', LIMITS.workers], ['downloadAttempts', LIMITS.attempts], ['downloadDelay', LIMITS.delay]],
  zooniverse: [
    ['uploadWorkers', LIMITS.workers], ['uploadAttempts', LIMITS.attempts], ['uploadDelay', LIMITS.delay],
    ['exportMaxSizeMb', LIMITS.fileSizeMb], ['exportImportTimeout', LIMITS.importTimeout],
  ],
  sequences: [['maxInterval', LIMITS.positive], ['imagesPerSequence', LIMITS.positive]],
}

function sectionValid(d: Draft, id: SectionId): boolean {
  if (id === 'zooniverse' && !d.exportClassifiedBy.trim()) return false
  return NUMBER_FIELDS[id].every(([key, limits]) => numberIn(d[key], limits) !== null)
}

function toUpdate(d: Draft): AppSettingsUpdate | null {
  if (!SECTIONS.every((s) => sectionValid(d, s.id))) return null
  const n = (key: NumberKey) => Number(d[key])
  return {
    GENERAL: { mode: d.expert ? 'expert' : 'normal', log_level: d.logLevel, show_welcome: d.showWelcome },
    TRAPPER: {
      base_url: d.trapperUrl.trim() || null, user_name: d.trapperUser.trim() || null, user_password: d.trapperPassword,
      default_research_project: Number(d.defaultResearchProject) || null,
      download_workers: n('downloadWorkers'), download_attempts: n('downloadAttempts'), download_retry_delay: n('downloadDelay'),
    },
    ZOONIVERSE: {
      user_name: d.zooUser.trim() || null, user_password: d.zooPassword,
      default_project: Number(d.defaultZooniverseProject) || null,
      default_workflow: d.defaultZooniverseProject ? Number(d.defaultZooniverseWorkflow) || null : null,
      upload_workers: n('uploadWorkers'), upload_attempts: n('uploadAttempts'), upload_retry_delay: n('uploadDelay'),
      export_classified_by: d.exportClassifiedBy.trim(), export_max_file_size_mb: n('exportMaxSizeMb'),
      export_import_timeout: n('exportImportTimeout'),
      export_output_dir: d.exportOutputDir.trim() || null,
    },
    SEQUENCES: {
      max_interval: n('maxInterval'), images_per_sequence: n('imagesPerSequence'), only_classified: d.onlyClassified,
      remove_middle_humans: d.removeHumans, remove_middle_vehicles: d.removeVehicles,
      collapse_empty_sequences: d.collapseEmpty,
    },
  }
}

// ── Layout pieces ───────────────────────────────────────────────────────

type SectionId = 'general' | 'trapper' | 'zooniverse' | 'sequences' | 'backup' | 'reports' | 'config'

const MODES: { value: 'normal' | 'expert'; label: string; hint: string }[] = [
  { value: 'normal', label: 'Normal', hint: 'No Filters step (the criteria of the Sequences section apply), and no choice of deployments: all are used.' },
  { value: 'expert', label: 'Expert', hint: 'Also the Filters step, the choice of deployments, sequence analysis, media lists, transfer tuning, the log, backups, the reports and several configs.' },
]

const SECTIONS: { id: SectionId; label: string; icon: () => ReactNode }[] = [
  { id: 'general', label: 'General', icon: SlidersIcon },
  { id: 'trapper', label: 'Data sources', icon: CameraIcon },
  { id: 'zooniverse', label: 'Citizen Science', icon: GlobeIcon },
  { id: 'sequences', label: 'Sequences', icon: LayersIcon },
  { id: 'backup', label: 'Backup', icon: DownloadIcon },
  { id: 'reports', label: 'Reports', icon: ReportsIcon },
  { id: 'config', label: 'Config', icon: FileIcon },
]

/** A card of settings of its own, with its title and what it is for. */
function GroupCard({ title, description, children }: { title: string; description?: ReactNode; children: ReactNode }) {
  return (
    <section aria-label={title} className="rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900/60 px-6 py-5 space-y-4">
      <div>
        <h5 className="text-base font-semibold text-zinc-900 dark:text-zinc-100">{title}</h5>
        {description && <p className={`${hintClass} mt-1 leading-relaxed max-w-prose`}>{description}</p>}
      </div>
      {children}
    </section>
  )
}

/** A card of settings: its blocks one under the other, each with its title and what it is for — as wildintel-uploader's. */
function SettingsCard({ children }: { children: ReactNode }) {
  return <div className="divide-y divide-zinc-200 dark:divide-zinc-800 rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900/60 px-6">{children}</div>
}

function CardBlock({ title, description, children }: { title: string; description?: ReactNode; children: ReactNode }) {
  return (
    <section className="py-5" aria-label={title}>
      <h6 className="text-base font-semibold text-zinc-900 dark:text-zinc-100">{title}</h6>
      {description && <p className={`${hintClass} mt-1 max-w-prose leading-relaxed`}>{description}</p>}
      <div className="mt-4 max-w-2xl space-y-3">{children}</div>
    </section>
  )
}

/** A filled, rounded field with its label inside, above the value. */
function BoxField({ label, error, children }: { label: string; error?: string | null; children: ReactNode }) {
  return (
    <div>
      <label className={[
        'block rounded-xl px-4 py-2 bg-zinc-100 dark:bg-zinc-800 border transition-colors',
        'focus-within:border-blue-500',
        error ? 'border-red-500' : 'border-transparent',
      ].join(' ')}>
        <span className="block text-xs text-zinc-500 dark:text-zinc-400">{label}</span>
        {children}
      </label>
      {error && <p className="text-xs text-red-600 dark:text-red-400 mt-1 px-1">{error}</p>}
    </div>
  )
}

const boxInput = 'block w-full bg-transparent text-base text-zinc-900 dark:text-zinc-100 placeholder:text-zinc-400 dark:placeholder:text-zinc-500 outline-none py-0.5'

function TextBox({ label, value, onChange, type = 'text', placeholder, mono }: {
  label: string; value: string; onChange: (v: string) => void; type?: 'text' | 'password'; placeholder?: string; mono?: boolean
}) {
  return (
    <BoxField label={label}>
      <input
        type={type} className={`${boxInput} ${mono ? 'font-mono text-sm' : ''}`} value={value} placeholder={placeholder} aria-label={label}
        onChange={(e) => onChange(e.target.value)} autoComplete={type === 'password' ? 'new-password' : 'off'}
      />
    </BoxField>
  )
}

function NumberBox({ label, value, limits, onChange, unit }: {
  label: string; value: string; limits: Limits; onChange: (v: string) => void; unit?: string
}) {
  const invalid = numberIn(value, limits) === null
  const range = limits.max === LIMITS.positive.max ? `at least ${limits.min}` : `from ${limits.min} to ${limits.max}`
  return (
    <BoxField label={label} error={invalid ? `${limits.decimal ? 'A number' : 'A whole number'} ${range}.` : null}>
      <span className="flex items-baseline gap-2">
        <input
          className={boxInput} inputMode={limits.decimal ? 'decimal' : 'numeric'} value={value} aria-invalid={invalid} aria-label={label}
          onChange={(e) => onChange(e.target.value)}
        />
        {unit && <span className={hintClass}>{unit}</span>}
      </span>
    </BoxField>
  )
}

const LOG_LEVELS: { value: LogLevel; label: string; hint: string }[] = [
  { value: 'ERROR', label: 'Error', hint: 'Only what went wrong.' },
  { value: 'WARNING', label: 'Warning', hint: 'Also what may be wrong: retries, failed images…' },
  { value: 'INFO', label: 'Info', hint: 'Also what the app does: each upload, download, export… started and finished.' },
  { value: 'DEBUG', label: 'Debug', hint: 'Everything: each image downloaded and uploaded, each Trapper and Zooniverse query, full tracebacks. Big logs — for tracking a problem down.' },
]

function CheckOption({ label, checked, onChange }: { label: string; checked: boolean; onChange: (v: boolean) => void }) {
  return (
    <label className="flex items-center gap-3 cursor-pointer py-1">
      <input
        type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)}
        className="w-5 h-5 rounded-md accent-blue-600 cursor-pointer"
      />
      <span className="text-base text-zinc-800 dark:text-zinc-200">{label}</span>
    </label>
  )
}

const btnOutline = 'px-3 h-10 flex items-center text-sm border border-zinc-300 dark:border-zinc-600 text-zinc-700 dark:text-zinc-300 rounded-xl hover:bg-zinc-100 dark:hover:bg-zinc-700 transition-colors disabled:opacity-40 disabled:cursor-not-allowed'
const outlineBtn = 'inline-flex items-center justify-center px-4 py-2 text-sm rounded-xl bg-zinc-100 dark:bg-zinc-800 text-zinc-800 dark:text-zinc-200 hover:bg-zinc-200 dark:hover:bg-zinc-700 transition-colors disabled:opacity-50'
const iconBtn = 'w-10 h-10 shrink-0 flex items-center justify-center rounded-xl bg-zinc-100 dark:bg-zinc-800 text-zinc-700 dark:text-zinc-300 hover:bg-zinc-200 dark:hover:bg-zinc-700 transition-colors'

type TestState = { kind: 'idle' } | { kind: 'testing' } | { kind: 'ok'; message: string } | { kind: 'error'; message: string }

/** "Test connection": runs the check with what's typed — not saved — and says
 * whether it worked. Remount it (key) when the typed values change, to drop a stale answer. */
function TestConnectionButton({ test }: { test: () => Promise<string> }) {
  const [state, setState] = useState<TestState>({ kind: 'idle' })

  async function run() {
    setState({ kind: 'testing' })
    try {
      setState({ kind: 'ok', message: await test() })
    } catch (e) {
      setState({ kind: 'error', message: e instanceof Error ? e.message : 'Could not connect.' })
    }
  }

  return (
    <div className="space-y-1">
      <button type="button" className={outlineBtn} disabled={state.kind === 'testing'} onClick={run}>
        {state.kind === 'testing' ? 'Testing…' : 'Test connection'}
      </button>
      {state.kind === 'ok' && <p className="text-xs text-emerald-700 dark:text-emerald-400 px-1" role="status">{state.message}</p>}
      {state.kind === 'error' && <p className="text-xs text-red-600 dark:text-red-400 px-1" role="alert">{state.message}</p>}
    </div>
  )
}

type UpdateState =
  | { kind: 'idle' } | { kind: 'checking' } | { kind: 'error'; message: string } | { kind: 'result'; check: UpdateCheck }

function RefreshIcon({ spinning = false }: { spinning?: boolean }) {
  return (
    <svg aria-hidden="true" viewBox="0 0 24 24" className={`h-4 w-4 fill-none stroke-current ${spinning ? 'animate-spin' : ''}`} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M21 12a9 9 0 0 0-15.5-6.2L3 8" /><path d="M3 3v5h5" /><path d="M3 12a9 9 0 0 0 15.5 6.2L21 16" /><path d="M16 16h5v5" />
    </svg>
  )
}

/** One button that walks through the update check: "Check for updates" → (if a newer
 * release exists) "Tap to download vX" → or "Tap to retry" when it couldn't tell. */
function UpdateCheckButton() {
  const [state, setState] = useState<UpdateState>({ kind: 'idle' })

  async function check() {
    setState({ kind: 'checking' })
    try {
      const result = await api.checkForUpdate()
      setState(result.error ? { kind: 'error', message: result.error } : { kind: 'result', check: result })
    } catch (e) {
      setState({ kind: 'error', message: e instanceof Error ? e.message : 'Could not check for updates.' })
    }
  }

  const result = state.kind === 'result' ? state.check : null
  const buttonClass = `${outlineBtn} gap-2`
  return (
    <>
      {result?.update_available ? (
        <a href={result.download_url ?? result.release_url ?? '#'} target="_blank" rel="noreferrer" className={`${buttonClass} no-underline`}>
          <RefreshIcon />Tap to download {result.latest}
        </a>
      ) : (
        <button type="button" className={buttonClass} disabled={state.kind === 'checking'} onClick={check}>
          <RefreshIcon spinning={state.kind === 'checking'} />{state.kind === 'checking' ? 'Checking…' : state.kind === 'error' ? 'Tap to retry' : 'Check for updates'}
        </button>
      )}
      {state.kind === 'error' && <p className="text-xs text-red-600 dark:text-red-400 px-1">{state.message}</p>}
      {result && !result.update_available && (
        <p className="text-xs text-emerald-700 dark:text-emerald-400 px-1" role="status">
          {result.current === 'dev' ? 'This is a development build — updates aren’t checked.' : `You’re up to date (version ${result.current}).`}
        </p>
      )}
      {result?.update_available && (
        <p className={`${hintClass} px-1`} role="status">Version {result.latest} is available — you have {result.current}.</p>
      )}
    </>
  )
}

const LINK_ICONS: Record<string, ReactNode> = {
  bug: <><path d="m8 2 1.9 1.9" /><path d="M14.1 3.9 16 2" /><path d="M9 7.1V6a3 3 0 0 1 6 0v1.1" /><path d="M12 20a6 6 0 0 1-6-6v-3a4 4 0 0 1 4-4h4a4 4 0 0 1 4 4v3a6 6 0 0 1-6 6Z" /><path d="M12 20v-9" /><path d="M6.5 13H2" /><path d="M17.5 13H22" /><path d="M3 21c0-2.1 1.7-3.9 3.8-4" /><path d="M20.2 17c2.1.1 3.8 1.9 3.8 4" /></>,
  book: <><path d="M12 7v14" /><path d="M3 18a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h5a4 4 0 0 1 4 4 4 4 0 0 1 4-4h5a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1h-6a3 3 0 0 0-3 3 3 3 0 0 0-3-3z" /></>,
  code: <><path d="m16 18 6-6-6-6" /><path d="m8 6-6 6 6 6" /></>,
  notes: <><path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z" /><polyline points="14 2 14 8 20 8" /><line x1="16" x2="8" y1="13" y2="13" /><line x1="16" x2="8" y1="17" y2="17" /></>,
}

/** The app, its version and the places to go for help: the update check on the left, the links on the right. */
function AboutBlock() {
  const [version, setVersion] = useState<string | null>(null)
  useEffect(() => {
    let cancelled = false
    Promise.resolve().then(() => api.checkVersion()).then((v) => { if (!cancelled) setVersion(v.current) }).catch(() => { /* the version is just not shown */ })
    return () => { cancelled = true }
  }, [])
  const issue = `${REPO_URL}/issues/new?body=${encodeURIComponent(
    `**Version:** ${version ?? 'unknown'}\n**Browser:** ${navigator.userAgent}\n\n**What happened?**\n\n**What did you expect?**\n\n**How to reproduce it**\n1. \n\n_Attach the log file (Settings › General › Log file) if you can._\n`,
  )}`
  const links = [
    { icon: 'bug', title: 'Report a problem', subtitle: 'Opens a GitHub issue directly filled in', href: issue },
    { icon: 'book', title: 'Documentation', subtitle: 'The user manual', href: DOCS_URL },
    { icon: 'code', title: 'GitHub', subtitle: 'Source code', href: REPO_URL },
    { icon: 'notes', title: 'What’s new', subtitle: 'Release notes', href: `${REPO_URL}/releases` },
  ]
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-6 rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900/60 p-6" aria-label="About the app" role="group">
      <div>
        <div className="flex items-center gap-3">
          <img src="/logo.png" alt="" width={56} height={56} className="h-14 w-14 rounded-2xl" />
          <div>
            <h4 className="text-2xl font-semibold leading-tight">WildINTEL Zooniverse</h4>
            {version !== null && (
              <p className="text-sm text-zinc-500 dark:text-zinc-400" aria-label="Version">{version === 'dev' ? 'Development build' : `Version ${version}`}</p>
            )}
          </div>
        </div>
        <div className="mt-5 space-y-2"><UpdateCheckButton /></div>
      </div>
      <ul className="grid grid-cols-2 gap-3">
        {links.map((l) => (
          <li key={l.title}>
            <a href={l.href} target="_blank" rel="noreferrer"
               className="flex h-full items-start gap-3 rounded-xl border border-zinc-200 dark:border-zinc-700 px-4 py-3 no-underline text-zinc-800 dark:text-zinc-200 hover:bg-zinc-100 dark:hover:bg-zinc-800/70 transition-colors">
              <svg aria-hidden="true" viewBox="0 0 24 24" className="h-5 w-5 shrink-0 fill-none stroke-current text-zinc-600 dark:text-zinc-300" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">{LINK_ICONS[l.icon]}</svg>
              <span>
                <span className="block text-sm font-semibold leading-tight">{l.title}</span>
                <span className="block text-xs text-zinc-500 dark:text-zinc-400">{l.subtitle}</span>
              </span>
            </a>
          </li>
        ))}
      </ul>
    </div>
  )
}

/** The settings files — the active one is what the app reads and saves; "+"
 * creates another from the default values. */
function ConfigsEditor({ onSwitched, onError }: { onSwitched: () => void; onError: (message: string) => void }) {
  const [configs, setConfigs] = useState<ConfigInfo[] | null>(null)
  const [adding, setAdding] = useState<{ name: string; error?: string } | null>(null)
  const fail = (e: unknown, fallback: string) => onError(e instanceof Error ? e.message : fallback)

  useEffect(() => {
    api.configs().then(setConfigs).catch((e) => fail(e, 'Could not load the configs.'))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  async function create() {
    if (!adding?.name.trim()) return
    try {
      setConfigs(await api.addConfig(adding.name))
      setAdding(null)
    } catch (e) {
      setAdding({ ...adding, error: e instanceof Error ? e.message : 'Could not create the config.' })
    }
  }

  async function activate(id: string) {
    try {
      setConfigs(await api.activateConfig(id))
      onSwitched()
    } catch (e) {
      fail(e, 'Could not switch config.')
    }
  }

  return (
    <div className="space-y-5 pt-3">
      <p className={`${hintClass} leading-relaxed max-w-prose`}>
        A config is a saved set of all your settings: the Trapper and Zooniverse accounts, the sequences and the folders.
        The active one is what the app reads and saves. You can keep several, for example one per Trapper account, and switch between them.
        A new one starts from the default values.
      </p>
      <Notice kind="warning">These files keep your passwords as plain text. Don&rsquo;t share a config file with anyone, and don&rsquo;t upload it anywhere.</Notice>
      <div className="flex items-center justify-between gap-4">
        <h5 className="text-base font-semibold text-zinc-900 dark:text-zinc-100">Your configs <span className="ml-1 text-sm font-normal text-zinc-500 dark:text-zinc-400">{configs?.length ?? 0}</span></h5>
        <button type="button" className={`${btnPrimary} inline-flex items-center gap-2`} aria-label="New config" onClick={() => setAdding({ name: '' })}>
          <span aria-hidden="true" className="text-lg leading-none">+</span> New config
        </button>
      </div>
      <div className="space-y-3">
        {configs?.map((c, i) => (
          <div key={c.id} className={`flex items-center gap-4 px-5 py-4 rounded-2xl border ${c.active ? 'border-blue-500 bg-blue-50 dark:bg-blue-950/30' : 'border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900/60'}`}>
            <span className={`w-10 h-10 flex items-center justify-center rounded-full text-sm font-semibold shrink-0 ${c.active ? 'bg-blue-600 text-white' : 'bg-zinc-200 dark:bg-zinc-700'}`} aria-hidden="true">#{i + 1}</span>
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2 flex-wrap">
                <p className="text-base font-semibold truncate">{c.name}</p>
                {c.active && <span className="text-xs px-2 py-0.5 rounded-md font-medium bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300">In use</span>}
              </div>
              <p className={`${hintClass} font-mono break-all`} aria-label={`${c.name} file location`}>{c.path}</p>
            </div>
            {!c.active && <button type="button" className={btnOutline} aria-label={`Use ${c.name}`} onClick={() => activate(c.id)}>Use this one</button>}
            <button
              type="button" className={iconBtn} aria-label={`Open ${c.name} folder`} title="Open the folder containing the config file"
              onClick={() => api.openConfigFolder(c.id).catch((e) => fail(e, 'Could not open the folder.'))}
            >
              <FolderIcon />
            </button>
            <a
              href={`/api/settings/configs/${encodeURIComponent(c.id)}/download`} download
              aria-label={`Download ${c.name}`} title="Download the config file" className={iconBtn}
            >
              <DownloadIcon />
            </a>
          </div>
        ))}
      </div>
      <p className={hintClass}>The default config can&rsquo;t be deleted. To delete the one in use, switch to another first. Switching takes effect straight away.</p>
      {adding && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4" onClick={() => setAdding(null)}>
          <div
            role="dialog" aria-modal="true" aria-label="New config"
            className="w-full max-w-md rounded-2xl bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-700 p-6 space-y-4"
            onClick={(e) => e.stopPropagation()}
          >
            <h5 className="text-lg font-semibold">New config</h5>
            <BoxField label="Name" error={adding.error ?? null}>
              <input
                className={boxInput} aria-label="Config name" autoFocus value={adding.name}
                onChange={(e) => setAdding({ name: e.target.value })} onKeyDown={(e) => { if (e.key === 'Enter') create() }}
              />
            </BoxField>
            <p className={hintClass}>It names the file, so keep it short.</p>
            <div className="flex items-center justify-end gap-2 pt-3 border-t border-zinc-200 dark:border-zinc-800">
              <button type="button" className={outlineBtn} onClick={() => setAdding(null)}>Cancel</button>
              <button type="button" className={btnPrimary} disabled={!adding.name.trim()} onClick={create}>Create</button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

/** Chooses one of the account's projects as the default, from the list the saved account gives. */
function DefaultProjectPicker({ label, value, onChange, load, hint, reloadKey = '', disabled = false }: {
  label: string
  value: string
  onChange: (value: string) => void
  load: () => Promise<{ value: string; label: string }[]>
  hint: string
  /** When it changes, the options are loaded again (the workflows of another project). */
  reloadKey?: string
  disabled?: boolean
}) {
  const [state, setState] = useState<{ status: 'loading' | 'ok' | 'error'; options: { value: string; label: string }[]; message?: string }>(
    { status: 'loading', options: [] },
  )
  useEffect(() => {
    let cancelled = false
    setState({ status: 'loading', options: [] })
    load()
      .then((options) => { if (!cancelled) setState({ status: 'ok', options }) })
      .catch((e) => { if (!cancelled) setState({ status: 'error', options: [], message: e instanceof Error ? e.message : 'Could not load them.' }) })
    return () => { cancelled = true }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- when the section opens, and when its key changes
  }, [reloadKey])
  // A saved default the list doesn't have (not reachable now) is kept, so saving doesn't lose it.
  const options = value && !state.options.some((o) => o.value === value)
    ? [...state.options, { value, label: `#${value}` }] : state.options
  return (
    <div>
      <BoxField label={label}>
        <select
          className={boxInput} value={value} aria-label={label} disabled={disabled || state.status === 'loading'}
          onChange={(e) => onChange(e.target.value)}
        >
          <option value="">{state.status === 'loading' ? 'Loading…' : 'None — choose each time'}</option>
          {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
        </select>
      </BoxField>
      <p className={`${hintClass} mt-1 px-1`}>
        {state.status === 'error' ? `${state.message} Save the account first, then come back to choose one.` : hint}
      </p>
    </div>
  )
}

// ── The page ────────────────────────────────────────────────────────────

interface Props {
  onClose: () => void
}

/** Edits the app's own settings.toml, one section at a time: the Trapper
 * and Zooniverse accounts and how an upload transfers images, and the
 * sequence criteria new runs start from. One Save saves every section. */
export default function SettingsPage({ onClose }: Props) {
  const [section, setSection] = useState<SectionId>('general')
  const [saved, setSaved] = useState<AppSettings | null>(null)
  const [draft, setDraft] = useState<Draft | null>(null)
  const [status, setStatus] = useState<{ kind: 'idle' | 'saving' | 'saved' | 'error'; message?: string }>({ kind: 'idle' })
  const [clearLog, setClearLog] = useState<{ kind: 'idle' | 'confirming' | 'clearing' | 'cleared' | 'error'; message?: string }>(
    { kind: 'idle' },
  )

  async function handleClearLog() {
    setClearLog({ kind: 'clearing' })
    try {
      await api.clearLog()
      setClearLog({ kind: 'cleared' })
    } catch (e) {
      setClearLog({ kind: 'error', message: e instanceof Error ? e.message : 'Could not clear the log.' })
    }
  }

  // Also called after switching config, which discards whatever wasn't saved.
  function reloadSettings() {
    api.getSettings()
      .then((s) => { setSaved(s); setDraft(toDraft(s)); setStatus({ kind: 'idle' }) })
      .catch((e) => setStatus({ kind: 'error', message: e instanceof Error ? e.message : 'Could not load the settings.' }))
  }

  useEffect(reloadSettings, [])

  function set<K extends keyof Draft>(key: K, value: Draft[K]) {
    setDraft((d) => (d && { ...d, [key]: value }))
    setStatus({ kind: 'idle' })
  }
  const text = (key: NumberKey) => (v: string) => set(key, v)
  const flag = (key: BoolKey) => (v: boolean) => set(key, v)

  const update = draft && toUpdate(draft)

  async function handleSave() {
    if (!update) return
    setStatus({ kind: 'saving' })
    try {
      const result = await api.saveSettings(update)
      setSaved(result)
      setDraft(toDraft(result))
      setStatus({ kind: 'saved' })
    } catch (e) {
      setStatus({ kind: 'error', message: e instanceof Error ? e.message : 'Could not save the settings.' })
    }
  }

  const passwordHint = (has: boolean) => (has ? 'A password is saved — leave it blank to keep it.' : 'No password saved yet.')
  const current = SECTIONS.find((s) => s.id === section)!
  // What the saved mode shows (it applies once saved); every section while the settings load.
  const expert = saved === null || saved.GENERAL.mode === 'expert'
  const shown = SECTIONS.filter((s) => expert || (s.id !== 'backup' && s.id !== 'reports' && s.id !== 'config'))

  return (
    <div className="mx-auto px-4 py-6 flex flex-col md:flex-row gap-6" style={{ maxWidth: 1000 }}>
      {/* Sidebar */}
      <nav className="md:w-56 shrink-0 md:border-r border-zinc-200 dark:border-zinc-800 md:pr-5" aria-label="Settings sections">
        <button
          type="button" onClick={onClose}
          className="flex items-center gap-2 px-3 py-2 mb-3 text-sm text-zinc-500 dark:text-zinc-400 hover:text-zinc-900 dark:hover:text-zinc-100 transition-colors"
        >
          <BackIcon />Back
        </button>
        <ul className="flex md:flex-col gap-2 overflow-x-auto">
          {shown.map(({ id, label, icon: SectionIcon }) => {
            const active = id === section
            const invalid = draft !== null && !sectionValid(draft, id)
            return (
              <li key={id} className="shrink-0">
                <button
                  type="button" onClick={() => setSection(id)} aria-current={active ? 'page' : undefined}
                  className={[
                    'w-full flex items-center gap-3 px-4 py-3 rounded-xl text-base transition-colors',
                    active
                      ? 'bg-blue-600 text-white'
                      : 'text-zinc-600 dark:text-zinc-300 hover:bg-zinc-100 dark:hover:bg-zinc-800',
                  ].join(' ')}
                >
                  <SectionIcon />
                  <span>{label}</span>
                  {invalid && <span className="ml-auto w-2 h-2 rounded-full bg-red-500" title="Has an invalid value" />}
                </button>
              </li>
            )
          })}
        </ul>
      </nav>

      {/* Section */}
      <div className="flex-1 min-w-0">
        <h4 className="text-2xl font-semibold mb-2">{current.label}</h4>

        {!draft && status.kind !== 'error' && <p className="text-sm text-zinc-500 dark:text-zinc-400 py-5">Loading…</p>}

        {draft && saved && section === 'general' && (
          <div className="space-y-5 pt-5">
            <AboutBlock />
            <GroupCard title="Mode" description="Normal shows what most people need. Expert also shows the advanced options. It applies once saved.">
              <div role="radiogroup" aria-label="Mode" className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {MODES.map((m) => (
                  <button key={m.value} type="button" role="radio" aria-checked={draft.expert === (m.value === 'expert')}
                          onClick={() => set('expert', m.value === 'expert')}
                          className={`text-left rounded-xl px-4 py-3 border transition-colors ${draft.expert === (m.value === 'expert') ? 'border-blue-500 bg-blue-50 dark:bg-blue-950/40' : 'border-zinc-200 dark:border-zinc-700 hover:bg-zinc-100 dark:hover:bg-zinc-800'}`}>
                    <span className="block text-sm font-semibold text-zinc-900 dark:text-zinc-100">{m.label}</span>
                    <span className={`block ${hintClass}`}>{m.hint}</span>
                  </button>
                ))}
              </div>
            </GroupCard>
            <GroupCard title="Welcome page" description="What the app opens on. Off, it goes straight to the wizard.">
              <CheckOption label="Show the welcome page" checked={draft.showWelcome} onChange={flag('showWelcome')} />
            </GroupCard>
            {expert && <GroupCard title="Activity log" description="The app writes down what it does, so a problem can be tracked down. Raise the detail only while you look for one, then lower it again. It applies right away.">
              <div role="radiogroup" aria-label="Level" className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {LOG_LEVELS.map((l) => (
                  <button key={l.value} type="button" role="radio" aria-checked={draft.logLevel === l.value} onClick={() => set('logLevel', l.value)}
                          className={`text-left rounded-xl px-4 py-3 border transition-colors ${draft.logLevel === l.value ? 'border-blue-500 bg-blue-50 dark:bg-blue-950/40' : 'border-zinc-200 dark:border-zinc-700 hover:bg-zinc-100 dark:hover:bg-zinc-800'}`}>
                    <span className="block text-sm font-semibold text-zinc-900 dark:text-zinc-100">{l.label}</span>
                    <span className={`block ${hintClass}`}>{l.hint}</span>
                  </button>
                ))}
              </div>
              {saved.GENERAL.log_level_override && (
                <p className="text-xs text-amber-700 dark:text-amber-400">
                  The environment variable <span className="font-mono">WILDINTEL_ZOONIVERSE_WEB_LOG_LEVEL</span> sets it
                  to <strong>{saved.GENERAL.log_level_override}</strong> for now — it wins over this setting.
                </p>
              )}
              <div className="pt-4 border-t border-zinc-200 dark:border-zinc-800 space-y-3">
                <div>
                  <h6 className="text-sm font-semibold text-zinc-900 dark:text-zinc-100">Log file</h6>
                  <p className={hintClass}>Rotated at 5 MB, keeping the last 5. Attach it to a bug report.</p>
                </div>
                <BoxField label="Location">
                  <span className="block font-mono text-sm text-zinc-900 dark:text-zinc-100 break-all py-0.5">{saved.GENERAL.log_file}</span>
                </BoxField>
                <div className="flex flex-wrap gap-2">
                  <a href="/api/settings/log" download className={`${outlineBtn} no-underline`}>Download log</a>
                  {clearLog.kind !== 'confirming' && (
                    <button
                      type="button" disabled={clearLog.kind === 'clearing'} onClick={() => setClearLog({ kind: 'confirming' })}
                      className="inline-flex items-center px-4 py-2 text-sm rounded-xl bg-zinc-100 dark:bg-zinc-800 text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-950/40 transition-colors disabled:opacity-50"
                    >
                      {clearLog.kind === 'clearing' ? 'Clearing…' : 'Clear log'}
                    </button>
                  )}
                </div>
                {clearLog.kind === 'confirming' && (
                  <div className="rounded-xl border border-red-200 dark:border-red-900 bg-red-50 dark:bg-red-950/40 p-3 text-sm text-zinc-700 dark:text-zinc-300">
                    <p>Delete the log file and its older copies? This can&rsquo;t be undone — download it first if you need it.</p>
                    <div className="flex gap-2 mt-2">
                      <button type="button" onClick={handleClearLog} className="px-4 py-1.5 rounded-xl bg-red-600 text-white hover:bg-red-700 transition-colors">
                        Yes, clear it
                      </button>
                      <button type="button" onClick={() => setClearLog({ kind: 'idle' })} className="px-4 py-1.5 rounded-xl bg-zinc-100 dark:bg-zinc-800 hover:bg-zinc-200 dark:hover:bg-zinc-700 transition-colors">
                        Cancel
                      </button>
                    </div>
                  </div>
                )}
                {clearLog.kind === 'cleared' && <p className="text-xs text-emerald-700 dark:text-emerald-400 px-1">Log cleared — a new one starts now.</p>}
                {clearLog.kind === 'error' && <p className="text-xs text-red-600 dark:text-red-400 px-1">{clearLog.message}</p>}
              </div>
            </GroupCard>}
          </div>
        )}

        {draft && saved && section === 'trapper' && (
          <div className="space-y-5 pt-5">
            <p className="text-sm text-zinc-500 dark:text-zinc-400">The platforms the images and the observations come from, and where the classifications go back to. Pick one to set it up. Trapper is the only one for now; others may come in a future version.</p>
            <div role="tablist" aria-label="Data sources" className="flex flex-wrap gap-2">
              <button type="button" role="tab" aria-selected="true"
                      className="inline-flex h-10 items-center gap-2 rounded-lg border border-blue-500 bg-blue-50 px-4 text-sm font-medium text-blue-700 dark:bg-blue-950/40 dark:text-blue-300">
                Trapper
                <span aria-hidden="true" title="Used" className="h-2 w-2 rounded-full bg-emerald-500" />
              </button>
            </div>
            <SettingsCard>
            <CardBlock title="Server" description="The Trapper instance images are fetched from.">
              <TextBox label="URL" value={draft.trapperUrl} onChange={(v) => set('trapperUrl', v)} placeholder="https://trapper.example.org" mono />
            </CardBlock>
            <CardBlock title="Account" description={passwordHint(saved.TRAPPER.has_password)}>
              <TextBox label="Username" value={draft.trapperUser} onChange={(v) => set('trapperUser', v)} />
              <TextBox label="Password" type="password" value={draft.trapperPassword} onChange={(v) => set('trapperPassword', v)} />
              <TestConnectionButton
                key={`${draft.trapperUrl}|${draft.trapperUser}|${draft.trapperPassword}`}
                test={async () => {
                  // Blank fields fall back to what's saved. Nothing is saved by testing.
                  const result = await api.trapperTestConnection(
                    { url: draft.trapperUrl.trim(), username: draft.trapperUser.trim(), password: draft.trapperPassword },
                    false,
                  )
                  const n = result.research_projects_count
                  return `Connected — ${n} research project${n === 1 ? '' : 's'} visible.`
                }}
              />
            </CardBlock>
            <CardBlock title="Default research project" description="The wizard chooses it by itself, from the account above.">
              <DefaultProjectPicker
                label="Research project" value={draft.defaultResearchProject} onChange={(v) => set('defaultResearchProject', v)}
                hint="Chosen when an image selection starts; you can still pick another."
                load={async () => (await api.trapperResearchProjects({ url: '', username: '', password: '' })).results
                  .map((p) => ({ value: String(p.pk), label: p.acronym && p.acronym !== p.name ? `${p.acronym} — ${p.name}` : p.name }))}
              />
            </CardBlock>
            {expert && <CardBlock title="Downloads" description="How an upload downloads each image from Trapper. Each retry waits twice as long as the one before.">
              <NumberBox label="Parallel downloads" value={draft.downloadWorkers} limits={LIMITS.workers} onChange={text('downloadWorkers')} unit="at once" />
              <NumberBox label="Attempts per download" value={draft.downloadAttempts} limits={LIMITS.attempts} onChange={text('downloadAttempts')} unit="including the first" />
              <NumberBox label="Seconds between retries" value={draft.downloadDelay} limits={LIMITS.delay} onChange={text('downloadDelay')} unit="before the first retry" />
            </CardBlock>}
            </SettingsCard>
          </div>
        )}

        {draft && saved && section === 'zooniverse' && (
          <div className="space-y-5 pt-5">
            <p className="text-sm text-zinc-500 dark:text-zinc-400">The citizen-science platforms the images can be uploaded to. Pick one to set it up. Zooniverse is the only one for now; others may come in a future version.</p>
            <div role="tablist" aria-label="Citizen-science platforms" className="flex flex-wrap gap-2">
              <button type="button" role="tab" aria-selected="true"
                      className="inline-flex h-10 items-center gap-2 rounded-lg border border-blue-500 bg-blue-50 px-4 text-sm font-medium text-blue-700 dark:bg-blue-950/40 dark:text-blue-300">
                Zooniverse
                <span aria-hidden="true" title="Used" className="h-2 w-2 rounded-full bg-emerald-500" />
              </button>
            </div>
            <SettingsCard>
            <CardBlock title="Account" description={passwordHint(saved.ZOONIVERSE.has_password)}>
              <TextBox label="Username" value={draft.zooUser} onChange={(v) => set('zooUser', v)} />
              <TextBox label="Password" type="password" value={draft.zooPassword} onChange={(v) => set('zooPassword', v)} />
              <TestConnectionButton
                key={`${draft.zooUser}|${draft.zooPassword}`}
                test={async () => {
                  // Blank fields fall back to what's saved. Nothing is saved by testing.
                  const result = await api.zooniverseTestConnection(
                    { username: draft.zooUser.trim(), password: draft.zooPassword }, false,
                  )
                  return `Connected as ${result.display_name || result.login}.`
                }}
              />
            </CardBlock>
            <CardBlock title="Default project and workflow" description="Every form that asks for them starts with these, from the account above.">
              <DefaultProjectPicker
                label="Zooniverse project" value={draft.defaultZooniverseProject}
                onChange={(v) => { set('defaultZooniverseProject', v); set('defaultZooniverseWorkflow', '') }}
                hint="Chosen on the Zooniverse step and wherever a project is asked for; you can still pick another."
                load={async () => (await api.zooniverseProjects({ username: '', password: '' })).results
                  .map((p) => ({ value: String(p.id), label: p.display_name }))}
              />
              <DefaultProjectPicker
                label="Zooniverse workflow" value={draft.defaultZooniverseWorkflow} onChange={(v) => set('defaultZooniverseWorkflow', v)}
                disabled={!draft.defaultZooniverseProject} reloadKey={draft.defaultZooniverseProject}
                hint={draft.defaultZooniverseProject
                  ? 'One of that project’s workflows: Retrieve classifications starts with it.'
                  : 'Choose a project first: a workflow belongs to one.'}
                load={async () => draft.defaultZooniverseProject
                  ? (await api.zooniverseWorkflows({ username: '', password: '' }, Number(draft.defaultZooniverseProject))).results
                    .map((w) => ({ value: String(w.id), label: `${w.display_name} (#${w.id})` }))
                  : []}
              />
            </CardBlock>
            {expert && <CardBlock title="Transfers" description="How images are uploaded to Zooniverse — and downloaded from it by Download subject sets (Utils). Each retry waits twice as long as the one before.">
              <NumberBox label="Parallel uploads" value={draft.uploadWorkers} limits={LIMITS.workers} onChange={text('uploadWorkers')} unit="at once — downloads too" />
              <NumberBox label="Attempts per upload" value={draft.uploadAttempts} limits={LIMITS.attempts} onChange={text('uploadAttempts')} unit="including the first — per download too" />
              <NumberBox label="Seconds between retries" value={draft.uploadDelay} limits={LIMITS.delay} onChange={text('uploadDelay')} unit="before the first retry" />
            </CardBlock>}
            <CardBlock title="Classifications export" description="The CSV of observations Retrieve classifications writes for Trapper's import.">
              <TextBox label="Folder" mono value={draft.exportOutputDir} placeholder="Blank: “exports” in the app’s documents folder" onChange={(v) => set('exportOutputDir', v)} />
              <BoxField label="Classified by" error={draft.exportClassifiedBy.trim() ? null : 'Who the observations are classified by, in Trapper.'}>
                <input
                  className={boxInput} value={draft.exportClassifiedBy} aria-label="Classified by"
                  onChange={(e) => set('exportClassifiedBy', e.target.value)}
                />
              </BoxField>
              <NumberBox label="Largest CSV" value={draft.exportMaxSizeMb} limits={LIMITS.fileSizeMb} onChange={text('exportMaxSizeMb')} unit="MB — bigger exports are split" />
              <NumberBox label="Import timeout" value={draft.exportImportTimeout} limits={LIMITS.importTimeout} onChange={text('exportImportTimeout')} unit="seconds Trapper has to import each CSV" />
            </CardBlock>
            </SettingsCard>
          </div>
        )}

        {draft && saved && section === 'sequences' && (
          <div className="space-y-5 pt-5">
            <p className="text-sm text-zinc-500 dark:text-zinc-400">
              What a new run&rsquo;s filters start from. In normal mode they are used as they are, with no Filters step; in expert mode each run can still change its own there.
            </p>
            <SettingsCard>
            <CardBlock title="Sequences" description="A longer gap between two consecutive images starts a new sequence. A few evenly spaced images of each are kept, first and last included.">
              <NumberBox label="Max. gap within a sequence" value={draft.maxInterval} limits={LIMITS.positive} onChange={text('maxInterval')} unit="seconds" />
              <NumberBox label="Images per sequence" value={draft.imagesPerSequence} limits={LIMITS.positive} onChange={text('imagesPerSequence')} />
            </CardBlock>
            <CardBlock title="Images" description={'Skip images with no observation, or only "unclassified" ones. Off, they take part in the sequences and can be uploaded.'}>
              <CheckOption label="Only classified images" checked={draft.onlyClassified} onChange={flag('onlyClassified')} />
            </CardBlock>
            <CardBlock title="Middle sequences" description="A deployment's first and last sequences (setting up and collecting the camera) keep them.">
              <CheckOption label="Remove humans" checked={draft.removeHumans} onChange={flag('removeHumans')} />
              <CheckOption label="Remove vehicles" checked={draft.removeVehicles} onChange={flag('removeVehicles')} />
            </CardBlock>
            <CardBlock title="Empty sequences" description="A sequence left with more than one image, all of them classified &ldquo;empty&rdquo;, is reduced to its second image.">
              <CheckOption label="Collapse empty sequences" checked={draft.collapseEmpty} onChange={flag('collapseEmpty')} />
            </CardBlock>
            </SettingsCard>
          </div>
        )}

        {section === 'backup' && <div className="pt-5"><BackupPanel onRestored={reloadSettings} /></div>}

        {section === 'reports' && <div className="pt-5"><ReportsDashboardPage /></div>}

        {section === 'config' && (
          <ConfigsEditor onSwitched={reloadSettings} onError={(message) => setStatus({ kind: 'error', message })} />
        )}

        {section !== 'backup' && section !== 'reports' && section !== 'config' && (
          <div className="flex items-center justify-end gap-4 pt-5 mt-2 border-t border-zinc-200 dark:border-zinc-800">
            {status.kind === 'error' && <p className="text-sm text-red-600 dark:text-red-400 mr-auto">{status.message}</p>}
            {status.kind === 'saved' && <p className="text-sm text-emerald-700 dark:text-emerald-400 mr-auto">Settings saved.</p>}
            {draft && !update && <p className="text-sm text-red-600 dark:text-red-400 mr-auto">Fix the values marked in red first.</p>}
            <button type="button" className={btnPrimary} disabled={!update || status.kind === 'saving'} onClick={handleSave}>
              {status.kind === 'saving' ? 'Saving…' : 'Save'}
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
