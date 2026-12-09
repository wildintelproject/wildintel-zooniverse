// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { useEffect, useRef, useState, type ReactNode } from 'react'
import { api } from '../api'
import { useExpert } from '../lib/preferences'
import { deploymentIds, isCamtrap } from '../types'
import type { MediaId, ImageResult, SessionSummary, UploadEvent } from '../types'
import ProgressBar from './ProgressBar'

const btnOutline = 'px-4 py-2 text-sm border border-zinc-300 dark:border-zinc-600 text-zinc-700 dark:text-zinc-300 rounded hover:bg-zinc-100 dark:hover:bg-zinc-700 transition-colors disabled:opacity-50 flex items-center gap-2'
const btnPrimary = 'px-4 py-2 text-sm bg-blue-600 text-white rounded hover:bg-blue-700 transition-colors disabled:opacity-40 disabled:cursor-not-allowed flex items-center gap-2'
const hintClass = 'text-xs text-zinc-500 dark:text-zinc-400 mt-1'

function SmallSpinner() {
  return <div className="w-4 h-4 border border-zinc-500 border-t-zinc-200 rounded-full animate-spin" />
}

/** One deployment of the run: waiting its turn, being fetched from Trapper,
 * then its kept images uploaded, a few at a time. */
interface DeploymentProgress {
  deployment_id: string
  status: 'waiting' | 'fetching' | 'uploading' | 'done'
  /** How many of its images it uploads — known once fetched. */
  selected: number
  /** What the preview of its fetch said: its images in the collection, the ones that are eligible, its sequences and the images removed from middle ones. */
  source: number
  candidates: number
  sequences: number
  removedMiddle: number
  uploaded: number
  /** Already uploaded by an earlier run of the session. */
  skipped: number
  failed: number
  /** Its images being downloaded or uploaded right now, oldest first. */
  inFlight: InFlight[]
}

interface InFlight {
  media_id: MediaId
  file_name: string
  step: 'download' | 'upload'
}

interface Run {
  dryRun: boolean
  /** Images the session's media lists left out. */
  filteredOut: number
  status: 'running' | 'done' | 'stopped' | 'error'
  error?: string
  /** The report the run left (its manifest), once it is kept. */
  reportId?: string
  subjectSet?: { name: string; id: number | null; exists: boolean }
  /** Listing the subject set's subjects, when asked to skip the images
   * already in it. */
  checking?: { done: number; total: number; media?: number }
  /** In the selection's own order — the one the backend follows. */
  deployments: DeploymentProgress[]
  failures: ImageResult[]
}

function newRun(session: SessionSummary, dryRun: boolean): Run {
  return {
    dryRun,
    filteredOut: 0,
    status: 'running',
    deployments: deploymentIds(session.selection).map((id) => ({
      deployment_id: id, status: 'waiting', selected: 0, source: 0, candidates: 0, sequences: 0, removedMiddle: 0, uploaded: 0, skipped: 0, failed: 0, inFlight: [],
    })),
    failures: [],
  }
}

/** A run that ended early has nothing in flight any more. */
function ended(run: Run, status: 'stopped' | 'error', error?: string): Run {
  return { ...run, status, error, deployments: run.deployments.map((d) => ({ ...d, inFlight: [] })) }
}

function processed(d: DeploymentProgress): number {
  return d.uploaded + d.skipped + d.failed
}

function updateDeployment(run: Run, id: string, update: (d: DeploymentProgress) => DeploymentProgress): Run {
  return { ...run, deployments: run.deployments.map((d) => (d.deployment_id === id ? update(d) : d)) }
}

function finished(d: DeploymentProgress): DeploymentProgress {
  return processed(d) >= d.selected ? { ...d, status: 'done' } : d
}

function reduce(run: Run, event: UploadEvent): Run {
  switch (event.type) {
    case 'start': return { ...run, subjectSet: event.subject_set }
    case 'checking': return { ...run, checking: { done: event.done, total: event.total } }
    case 'checked': return { ...run, checking: { done: event.subjects, total: event.subjects, media: event.media } }
    case 'fetching': return updateDeployment(run, event.deployment_id, (d) => ({ ...d, status: 'fetching' }))
    case 'deployment':
      return updateDeployment(
        { ...run, filteredOut: run.filteredOut + (event.filtered_out ?? 0) }, event.deployment_id,
        (d) => finished({ ...d, status: 'uploading', selected: event.selected, source: event.images, candidates: event.candidates, sequences: event.sequences, removedMiddle: event.removed_middle }),
      )
    case 'step':
      return updateDeployment(run, event.deployment_id, (d) => {
        const current = { media_id: event.media_id, file_name: event.file_name, step: event.step }
        const known = d.inFlight.some((f) => f.media_id === event.media_id)
        return {
          ...d,
          inFlight: known ? d.inFlight.map((f) => (f.media_id === event.media_id ? current : f)) : [...d.inFlight, current],
        }
      })
    case 'image': {
      const next = updateDeployment(run, event.deployment_id, (d) => finished({
        ...d, [event.status]: d[event.status] + 1, inFlight: d.inFlight.filter((f) => f.media_id !== event.media_id),
      }))
      return event.status === 'failed' ? { ...next, failures: [...next.failures, event] } : next
    }
    case 'done': return { ...run, status: 'done' }
    case 'report': return { ...run, reportId: event.report_id }
    default: return run
  }
}

/** A deployment's share of the work done, from 0 to 1. */
function fraction(d: DeploymentProgress): number {
  if (d.status === 'done') return 1
  return d.status === 'uploading' && d.selected > 0 ? processed(d) / d.selected : 0
}

/** `from`: where the images come from. */
function DeploymentRow({ d, verb, from }: { d: DeploymentProgress; verb: string; from: string }) {
  const status = {
    waiting: 'Waiting',
    fetching: `Fetching images from ${from}…`,
    uploading: `${processed(d).toLocaleString()} of ${d.selected.toLocaleString()} ${verb}`,
    done: d.selected === 0 ? 'Nothing to upload' : `${d.uploaded.toLocaleString()} ${verb}`,
  }[d.status]
  return (
    <li className="py-2">
      <div className="flex items-center justify-between gap-3 text-xs mb-1">
        <span className="font-mono text-zinc-700 dark:text-zinc-300 flex items-center gap-1.5">
          {d.status === 'fetching' && <SmallSpinner />}
          {d.status === 'done' && <span className="text-emerald-600">✓</span>}
          {d.deployment_id}
        </span>
        <span className={d.status === 'waiting' ? 'text-zinc-400 dark:text-zinc-500' : 'text-zinc-600 dark:text-zinc-300'}>
          {status}
          {d.skipped > 0 && <span className="text-zinc-500 dark:text-zinc-400"> · {d.skipped.toLocaleString()} already uploaded</span>}
          {d.failed > 0 && <span className="text-red-600 dark:text-red-400"> · {d.failed.toLocaleString()} failed</span>}
        </span>
      </div>
      <ProgressBar
        percent={Math.round(fraction(d) * 100)} label={d.deployment_id}
        tone={d.status === 'done' ? (d.failed > 0 ? 'amber' : 'emerald') : 'blue'}
      />
      {d.inFlight.length > 0 && (
        <ul className="mt-1.5 space-y-0.5" aria-label={`${d.deployment_id} in progress`}>
          {d.inFlight.map((f) => (
            <li key={f.media_id} className="flex items-center gap-1.5 text-[11px] font-mono text-zinc-500 dark:text-zinc-400 min-w-0">
              <span
                className={f.step === 'download' ? 'text-sky-600 dark:text-sky-400' : 'text-violet-600 dark:text-violet-400'}
                title={f.step === 'download' ? `Downloading from ${from}` : 'Uploading to Zooniverse'}
              >
                {f.step === 'download' ? '↓' : '↑'}
              </span>
              <span className="truncate">{f.file_name}</span>
            </li>
          ))}
        </ul>
      )}
    </li>
  )
}

const BAND = {
  info: 'bg-blue-50 dark:bg-[#1b2540] text-blue-900 dark:text-blue-100',
  ok: 'bg-emerald-50 dark:bg-emerald-950/40 text-emerald-900 dark:text-emerald-100',
  warn: 'bg-amber-50 dark:bg-amber-950/30 text-amber-900 dark:text-amber-100',
  error: 'bg-red-50 dark:bg-red-950/40 text-red-900 dark:text-red-100',
}
const BAND_ICON = { info: 'text-blue-500', ok: 'text-emerald-500', warn: 'text-amber-500', error: 'text-red-500' }
const BAND_BADGE = {
  info: 'border-blue-300 bg-blue-100 text-blue-700 dark:border-blue-500/50 dark:bg-blue-500/10 dark:text-blue-300',
  ok: 'border-emerald-300 bg-emerald-100 text-emerald-700 dark:border-emerald-500/50 dark:bg-emerald-500/10 dark:text-emerald-300',
  warn: 'border-amber-300 bg-amber-100 text-amber-800 dark:border-amber-500/50 dark:bg-amber-500/10 dark:text-amber-300',
  error: 'border-red-300 bg-red-100 text-red-700 dark:border-red-500/50 dark:bg-red-500/10 dark:text-red-300',
}
const BAND_PATHS = {
  info: <><circle cx="12" cy="12" r="9" /><path d="M12 11v5M12 8h.01" /></>,
  ok: <><circle cx="12" cy="12" r="9" /><path d="M8 12l3 3 5-6" /></>,
  warn: <><path d="M12 3 2 20h20L12 3z" /><path d="M12 10v4M12 17h.01" /></>,
  error: <><circle cx="12" cy="12" r="9" /><path d="M9 9l6 6M15 9l-6 6" /></>,
}

/** What the run says at the top, as a message: that nothing is sent yet, that it goes on, or how it ended — in the colour of how it went. */
function Band({ tone, title, children, badge }: { tone: keyof typeof BAND; title: string; children?: ReactNode; badge: string }) {
  return (
    <div role="status" className={`flex flex-wrap items-center gap-4 border-b border-zinc-200 dark:border-zinc-800 px-6 py-4 ${BAND[tone]}`}>
      <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full border border-current/30 ${BAND_ICON[tone]}`}>
        <svg aria-hidden="true" viewBox="0 0 24 24" className="h-5 w-5 fill-none stroke-current" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">{BAND_PATHS[tone]}</svg>
      </span>
      <div className="min-w-[14rem] flex-1">
        <p className="text-lg font-semibold">{title}</p>
        {children && <p className="text-sm opacity-80">{children}</p>}
      </div>
      <span className={`rounded-full border px-3 py-1 text-xs font-bold uppercase tracking-wide ${BAND_BADGE[tone]}`}>{badge}</span>
    </div>
  )
}


function Glyph({ children }: { children: ReactNode }) {
  return <svg aria-hidden="true" viewBox="0 0 24 24" className="h-4 w-4 shrink-0 fill-none stroke-current" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">{children}</svg>
}

function Pill({ children, tone }: { children: ReactNode; tone: 'green' | 'grey' | 'blue' | 'amber' }) {
  const colors = {
    green: 'bg-emerald-100 dark:bg-emerald-900/40 text-emerald-700 dark:text-emerald-300',
    grey: 'bg-zinc-100 dark:bg-zinc-800 text-zinc-600 dark:text-zinc-400',
    blue: 'bg-blue-100 dark:bg-blue-900/40 text-blue-700 dark:text-blue-300',
    amber: 'bg-amber-100 dark:bg-amber-900/40 text-amber-800 dark:text-amber-300',
  }[tone]
  return <span className={`shrink-0 rounded-full px-2.5 py-0.5 text-xs font-semibold ${colors}`}>{children}</span>
}

function SummaryTile({ value, label, tone }: { value: string; label: string; tone?: 'green' | 'amber' }) {
  const color = tone === 'green' ? 'text-emerald-600 dark:text-emerald-400' : tone === 'amber' ? 'text-amber-600 dark:text-amber-400' : 'text-zinc-900 dark:text-zinc-100'
  return (
    <div className={`rounded-xl border px-5 py-4 ${tone === 'green' ? 'border-emerald-500/40' : 'border-zinc-200 dark:border-zinc-700'} bg-white/60 dark:bg-zinc-900/60`}>
      <p className={`text-3xl font-bold ${color}`}>{value}</p>
      <p className="text-sm text-zinc-500 dark:text-zinc-400">{label}</p>
    </div>
  )
}

/** A deployment of a run that has ended: what became of it. */
function DeploymentResult({ d, dryRun }: { d: DeploymentProgress; dryRun: boolean }) {
  const reached = d.status === 'done'
  const bad = d.failed > 0 || !reached
  return (
    <li className="flex items-center gap-3 px-5 py-3">
      <svg aria-hidden="true" viewBox="0 0 24 24" className={`h-5 w-5 shrink-0 fill-none stroke-current ${bad ? 'text-amber-500' : 'text-emerald-600 dark:text-emerald-400'}`} strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
        {bad ? BAND_PATHS.warn : BAND_PATHS.ok}
      </svg>
      <span className="min-w-0 flex-1">
        <span className="block font-mono text-sm font-semibold text-zinc-900 dark:text-zinc-100">{d.deployment_id}</span>
        <span className="block text-xs text-zinc-500 dark:text-zinc-400">
          {!reached && d.uploaded + d.skipped + d.failed === 0 ? 'Not reached' : d.selected === 0 ? 'Nothing to upload' : `${d.uploaded.toLocaleString()} ${dryRun ? 'simulated' : 'uploaded'}`}
          {d.skipped > 0 && <> · {d.skipped.toLocaleString()} already uploaded</>}
          {d.failed > 0 && <span className="text-red-600 dark:text-red-400"> · {d.failed.toLocaleString()} failed</span>}
        </span>
      </span>
      <Pill tone={bad ? 'amber' : 'green'}>{!reached ? 'Not finished' : d.failed > 0 ? 'With failures' : dryRun ? 'Simulated' : 'Uploaded'}</Pill>
    </li>
  )
}

function subjectSetText(run: Run): string {
  const { id, exists } = run.subjectSet!
  if (run.dryRun) return exists ? `exists (#${id}) — the images would be added to it.` : 'doesn’t exist yet — the upload would create it.'
  return exists ? `adding the images to it (#${id}).` : `created (#${id}).`
}

interface Props {
  session: SessionSummary
  /** Once an upload has finished: to begin another one. */
  onNext?: () => void
  /** Once an upload has finished: back to the menu of the tasks. */
  onMenu?: () => void
  /** Where the run is, for the page to show what fits: the review before it, nothing but the run while it goes. */
  onPhase?: (phase: 'idle' | 'running' | 'over') => void
}

/** Runs the session's upload — or a dry run of it — deployment by
 * deployment, with a progress bar for each and one for the whole run. A dry
 * run fetches and chooses the images from Trapper exactly as the upload
 * does, and looks the subject set up, but only simulates the downloads and
 * uploads. */
export default function UploadRunPanel({ session, onNext, onMenu, onPhase }: Props) {
  const camtrap = isCamtrap(session.selection)
  const from = camtrap ? 'the package' : 'Trapper'
  const [run, setRun] = useState<Run | null>(null)
  const [confirming, setConfirming] = useState(false)
  // Off by default: listing a big subject set takes minutes.
  const expert = useExpert()
  const [skipInSubjectSet, setSkipInSubjectSet] = useState(false)
  // Aborts the running request — on Stop or leaving the step. For a real
  // upload, that stops it.
  const abortRef = useRef<AbortController | null>(null)

  useEffect(() => () => abortRef.current?.abort(), [])
  const [savedOpen, setSavedOpen] = useState(true)
  const phase = run === null ? 'idle' : run.status === 'running' ? 'running' : 'over'
  useEffect(() => {
    onPhase?.(phase)
    return () => onPhase?.('idle')
  }, [phase]) // eslint-disable-line react-hooks/exhaustive-deps -- when it changes

  function stop() {
    abortRef.current?.abort()
    abortRef.current = null
  }

  async function start(dryRun: boolean) {
    stop()
    setConfirming(false)
    const controller = new AbortController()
    abortRef.current = controller
    setRun(newRun(session, dryRun))
    const call = dryRun ? api.uploadDryRun : api.uploadStart
    try {
      await call(session.task_id, (event) => setRun((r) => (r && reduce(r, event))), controller.signal, { skipInSubjectSet })
    } catch (e) {
      if (controller.signal.aborted) {
        setRun((r) => (r && r.status === 'running' ? ended(r, 'stopped') : r))
      } else {
        const message = e instanceof Error ? e.message : dryRun ? 'The dry run failed.' : 'The upload failed.'
        setRun((r) => ended(r ?? newRun(session, dryRun), 'error', message))
      }
    } finally {
      if (abortRef.current === controller) abortRef.current = null
    }
  }

  const running = run?.status === 'running'
  const verb = run?.dryRun === false ? 'uploaded' : 'simulated'
  const lastDryRun = session.last_dry_run
  const lastUpload = session.phase === 'uploading' ? session.upload : undefined
  const totals = run && run.deployments.reduce(
    (t, d) => ({
      uploaded: t.uploaded + d.uploaded, skipped: t.skipped + d.skipped, failed: t.failed + d.failed,
      selected: t.selected + d.selected, fetched: t.fetched + (d.status === 'uploading' || d.status === 'done' ? 1 : 0),
    }),
    { uploaded: 0, skipped: 0, failed: 0, selected: 0, fetched: 0 },
  )
  // Each deployment weighs the same: its image count is only known once
  // it's fetched, and a bar counting images would jump back each time one is.
  const percent = run && run.deployments.length
    ? Math.round((run.deployments.reduce((sum, d) => sum + fraction(d), 0) / run.deployments.length) * 100)
    : 0
  const allFetched = run !== null && totals !== null && totals.fetched === run.deployments.length

  const over = run !== null && run.status !== 'running'
  // What the run's fetches said, added up: where the images came from and what was left out on the way.
  const sum = (key: 'source' | 'candidates' | 'sequences' | 'removedMiddle') => (run?.deployments ?? []).reduce((n, d) => n + d[key], 0)
  const source = sum('source')
  const sequences = sum('sequences')
  const removals = run ? [
    { n: source - sum('candidates'), label: session.criteria?.only_classified ? 'Unclassified skipped' : 'Not eligible' },
    { n: Math.max(0, sum('candidates') - sum('removedMiddle') - (totals?.selected ?? 0) - run.filteredOut), label: 'Sequence cap' },
    { n: sum('removedMiddle'), label: 'Middle images removed' },
    { n: run.filteredOut, label: 'Media lists' },
  ].filter((r) => r.n > 0) : []
  const retry = over && !run.dryRun && (run.status !== 'done' || (totals?.failed ?? 0) > 0)
  const failedCount = totals?.failed ?? 0

  // The question of the confirmation, before anything is created in Zooniverse.
  const confirmation = confirming && (
    <div role="alert" className="mb-4 flex items-start gap-4 rounded-2xl border border-amber-300 dark:border-amber-900/60 bg-amber-50 dark:bg-amber-950/30 px-5 py-4 text-amber-900 dark:text-amber-200">
      <div className="flex-1 text-sm">
        <p className="mb-1 text-base font-semibold">This creates the subjects in Zooniverse</p>
        <p>
          Upload the images to <strong>{session.destination?.project.name}</strong>, subject set{' '}
          <span className="font-mono">{session.destination?.subject_set_name}</span>? This creates the subjects in
          Zooniverse — this app can&rsquo;t remove them afterwards. Images that this session has already uploaded are skipped
          {skipInSubjectSet ? ', and so are those uploaded in earlier sessions' : ''}.
        </p>
        <p className="mt-1 text-xs opacity-80">Keep this page open while it runs: closing it or pressing Stop stops the upload.</p>
        <div className="mt-3 flex gap-2">
          <button type="button" className={btnPrimary} onClick={() => start(false)}>Yes, upload</button>
          <button type="button" className={btnOutline} onClick={() => setConfirming(false)}>Cancel</button>
        </div>
      </div>
    </div>
  )

  const failuresTable = run && run.failures.length > 0 && (
    <div className="mb-5 max-h-60 overflow-auto rounded-xl border border-zinc-200 dark:border-zinc-700">
      <table className="w-full text-xs" aria-label="Images that failed">
        <thead className="bg-zinc-100/80 text-left text-zinc-500 dark:bg-zinc-950/60 dark:text-zinc-400">
          <tr>
            <th className="px-4 py-2 font-medium">Media</th>
            <th className="px-4 py-2 font-medium">Deployment</th>
            <th className="px-4 py-2 font-medium">Step</th>
            <th className="px-4 py-2 font-medium">Error</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-zinc-200 dark:divide-zinc-700">
          {run.failures.map((f) => (
            <tr key={f.media_id}>
              <td className="px-4 py-1.5 font-mono">{f.media_id}</td>
              <td className="px-4 py-1.5 font-mono">{f.deployment_id}</td>
              <td className="px-4 py-1.5">{f.step}</td>
              <td className="px-4 py-1.5 text-red-600 dark:text-red-400">{f.detail}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )

  return (
    <section aria-label="Upload" className="overflow-hidden rounded-2xl border border-blue-300/60 dark:border-blue-900/60 bg-white dark:bg-zinc-900 shadow-xl">
      {!run && <Band tone="info" title="Nothing is sent until you confirm" badge="Ready to upload">
        Check the configuration above, then run a Dry run to verify counts or press Upload to Zooniverse.
      </Band>}
      {running && run && <Band tone="info" title={run.dryRun ? 'Dry run in progress' : 'Upload in progress'} badge="Running">
        Nothing is changed by a dry run; an upload creates the subjects in Zooniverse.
      </Band>}
      {run?.status === 'stopped' && (
        <Band tone="warn" title={run.dryRun ? 'Dry run cut short' : 'Upload cut short'} badge="Partial">
          {run.dryRun ? 'Stopped — only the images above were simulated.' : 'Stopped — the images above stay uploaded; uploading again skips them.'}
        </Band>
      )}
      {run?.status === 'error' && <Band tone="error" title={run.dryRun ? 'The dry run failed' : 'The upload failed'} badge="Failed">{run.error}</Band>}

      {over && run && totals ? (
        <div className="space-y-4 p-6">
          {run.status === 'done' && (
            <section role="status" aria-label="Summary" className={`rounded-2xl border border-l-4 p-5 ${failedCount > 0 ? 'border-amber-500/40 border-l-amber-500 bg-amber-50 dark:bg-amber-950/20' : 'border-emerald-500/40 border-l-emerald-500 bg-emerald-50 dark:bg-emerald-950/20'}`}>
              <div className="flex flex-wrap items-center gap-3">
                <span className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-bold uppercase tracking-wide ${failedCount > 0 ? BAND_BADGE.warn : BAND_BADGE.ok}`}>
                  <svg aria-hidden="true" viewBox="0 0 24 24" className="h-3.5 w-3.5 fill-none stroke-current" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5" /></svg>
                  {failedCount > 0 ? 'Upload finished, with failures' : run.dryRun ? 'Dry run complete' : 'Upload complete'}
                </span>
                <span className="text-base font-semibold text-zinc-900 dark:text-zinc-100">
                  {run.dryRun
                    ? <>Dry run finished: {totals.uploaded.toLocaleString()} images would be uploaded</>
                    : <>Upload finished: {totals.uploaded.toLocaleString()} images uploaded</>}
                  {totals.skipped > 0 && <>, {totals.skipped.toLocaleString()} already uploaded</>}
                  {failedCount > 0 && <>, {failedCount.toLocaleString()} failed</>}
                  {run.filteredOut > 0 && <>, {run.filteredOut.toLocaleString()} left out by the media lists</>}.
                </span>
              </div>
              <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-300">
                {run.dryRun ? 'Nothing was sent to Zooniverse.' : failedCount > 0 ? 'Upload again to retry the failed ones.' : 'All the images are in the subject set.'}
              </p>
              <div className="mt-3 flex flex-wrap items-center gap-3">
                {run.reportId && (
                  <a className={`${btnOutline} inline-flex items-center gap-2`} href={api.reportUrl(run.reportId, 'csv')} download>
                    <Glyph><path d="M12 4v12M7 11l5 5 5-5M4 20h16" /></Glyph>{run.dryRun ? 'Download the dry-run manifest (.csv)' : 'Download the manifest (.csv)'}
                  </a>
                )}
                {run.dryRun && (
                  <button type="button" className={btnOutline} onClick={() => { stop(); setRun(null); setConfirming(false) }}>Clear dry run</button>
                )}
              </div>
              <div className="mt-4 grid grid-cols-2 gap-3 lg:grid-cols-4">
                <SummaryTile value={source.toLocaleString()} label="Source images" />
                <SummaryTile value={totals.selected.toLocaleString()} label={`Selected to upload (${sequences.toLocaleString()} sequences)`} tone="green" />
                <SummaryTile value={Math.max(0, source - totals.selected).toLocaleString()} label="Filtered out" />
                <SummaryTile value={failedCount.toLocaleString()} label="Failed images" tone={failedCount > 0 ? 'amber' : undefined} />
              </div>
              {removals.length > 0 && (
                <ul aria-label="What was filtered out" className="mt-4 flex flex-wrap gap-2">
                  {removals.map((r) => (
                    <li key={r.label} className="rounded-full border border-zinc-300 bg-zinc-100 px-3 py-1 font-mono text-xs text-zinc-600 dark:border-zinc-700 dark:bg-zinc-800/60 dark:text-zinc-300">{r.label}: {r.n.toLocaleString()}</li>
                  ))}
                </ul>
              )}
            </section>
          )}
          <section aria-label={run.dryRun ? 'What would be saved' : 'What was saved'} className="rounded-2xl border border-zinc-200 dark:border-zinc-700 bg-zinc-50/60 dark:bg-zinc-800/30 p-5">
            <button type="button" aria-expanded={savedOpen} onClick={() => setSavedOpen((o) => !o)}
                    className={`flex w-full items-center gap-2 text-left text-sm font-bold uppercase tracking-wide text-zinc-800 dark:text-zinc-100 ${savedOpen ? 'mb-4 border-b border-zinc-200 pb-3 dark:border-zinc-700' : ''}`}>
              <svg aria-hidden="true" viewBox="0 0 24 24" className="h-5 w-5 fill-none stroke-emerald-400" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" /><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" /></svg>
              {run.dryRun ? 'What would be saved' : 'What was saved'}
              <svg aria-hidden="true" viewBox="0 0 24 24" className={`ml-auto h-4 w-4 fill-none stroke-current transition-transform ${savedOpen ? '' : '-rotate-90'}`} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M6 9l6 6 6-6" /></svg>
            </button>
            {savedOpen && (
              <>
                <dl className="divide-y divide-zinc-200 text-sm dark:divide-zinc-700">
                  {([
                    ['Project', <span key="p" className="font-semibold">{session.destination?.project.name}</span>],
                    ['Subject set', <span key="s" className="font-mono">{run.subjectSet?.name ?? session.destination?.subject_set_name}{run.subjectSet?.id ? ` (#${run.subjectSet.id})` : ''}{run.subjectSet ? (run.subjectSet.exists ? ' · already there' : run.dryRun ? ' · would be created' : ' · created') : ''}</span>],
                    [run.dryRun ? 'Would be uploaded' : 'Uploaded', <span key="u" className="font-mono font-semibold text-emerald-600 dark:text-emerald-400">{totals.uploaded.toLocaleString()} images</span>],
                    ['Already uploaded', <span key="k" className="font-mono">{totals.skipped.toLocaleString()} skipped</span>],
                    ['Failed', <span key="f" className={`font-mono ${failedCount > 0 ? 'font-semibold text-red-600 dark:text-red-400' : ''}`}>{failedCount.toLocaleString()}</span>],
                    ...(run.filteredOut > 0 ? [['Left out', <span key="o" className="font-mono">{run.filteredOut.toLocaleString()} by the media lists</span>] as [string, ReactNode]] : []),
                  ] as [string, ReactNode][]).map(([term, value]) => (
                    <div key={term} className="grid grid-cols-[9rem_1fr] gap-4 py-3">
                      <dt className="text-zinc-500 dark:text-zinc-400">{term}</dt>
                      <dd className="text-zinc-900 dark:text-zinc-100">{value}</dd>
                    </div>
                  ))}
                </dl>
                <ul className="mt-3 divide-y divide-zinc-200 overflow-hidden rounded-xl border border-zinc-200 dark:divide-zinc-700 dark:border-zinc-700">
                  {run.deployments.map((d) => <DeploymentResult key={d.deployment_id} d={d} dryRun={run.dryRun} />)}
                </ul>
                {failuresTable && <div className="mt-3">{failuresTable}</div>}
                {!run.dryRun && (
                  <p className="mt-3 text-xs text-zinc-500 dark:text-zinc-400">
                    Link the subject set to an active workflow in the project’s Zooniverse Lab so volunteers can classify it — this app does not modify workflows.
                  </p>
                )}
              </>
            )}
          </section>

          {confirmation}

          {/* what comes next is asked as it is when a visit or a deployment is added: the question, then the options — one of them the main one */}
          <div role="group" aria-label="What next">
            <section aria-label="Next" className="rounded-2xl border border-zinc-200 dark:border-zinc-700 bg-zinc-50/60 dark:bg-zinc-800/30 p-5">
              <h6 className="mb-4 flex items-center gap-2 border-b border-zinc-200 dark:border-zinc-700 pb-3 text-sm font-bold uppercase tracking-wide text-zinc-800 dark:text-zinc-100">
                <svg aria-hidden="true" viewBox="0 0 24 24" className="h-5 w-5 fill-none stroke-sky-400" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M5 12h14M13 6l6 6-6 6" /></svg>
                Next
              </h6>
              <p className="mb-4 text-sm text-zinc-600 dark:text-zinc-300">
                {run.dryRun ? 'Does it look right? Upload the images for real.' : retry ? 'Some images did not go up. Do you want to try them again?' : 'Do you want to upload more images?'}
              </p>
              {(run.dryRun || retry) ? (
                <button type="button" className={`${btnPrimary} inline-flex w-full items-center justify-center gap-2 !h-14 text-base font-semibold`} disabled={confirming} onClick={() => setConfirming(true)}>
                  <Glyph><path d="M12 16V4M7 9l5-5 5 5M4 20h16" /></Glyph>{run.dryRun ? 'Upload to Zooniverse' : 'Upload again'}
                </button>
              ) : onNext && (
                <button type="button" className={`${btnPrimary} inline-flex w-full items-center justify-center gap-2 !h-14 text-base font-semibold`} onClick={onNext}>
                  <Glyph><path d="M12 5v14M5 12h14" /></Glyph>Upload more images
                </button>
              )}
            </section>
            <div className="mt-4 flex flex-wrap items-center gap-x-6 gap-y-2 text-sm text-zinc-500 dark:text-zinc-400">
              <span>Or</span>
              {run.dryRun && <button type="button" className="text-zinc-800 hover:text-blue-600 dark:text-zinc-200 dark:hover:text-blue-400" onClick={() => start(true)}>Dry run again</button>}
              {!run.dryRun && retry && onNext && <button type="button" className="text-zinc-800 hover:text-blue-600 dark:text-zinc-200 dark:hover:text-blue-400" onClick={onNext}>Upload more images</button>}
              {!run.dryRun && session.destination && (
                <a className="text-zinc-800 hover:text-blue-600 dark:text-zinc-200 dark:hover:text-blue-400" href={`https://www.zooniverse.org/lab/${session.destination.project.id}`} target="_blank" rel="noopener noreferrer">Open in Zooniverse Lab<span aria-hidden="true"> ↗</span></a>
              )}
              {onMenu && <button type="button" aria-label="Back to the menu" className="text-zinc-800 hover:text-blue-600 dark:text-zinc-200 dark:hover:text-blue-400" onClick={onMenu}><span aria-hidden="true">← </span>Menu</button>}
            </div>
          </div>
        </div>
      ) : (
      <div className="p-6">
        {/* Normal mode never lists the subject set: only this session's own uploads are skipped. */}
        {!running && expert && (
          <label className="mb-5 flex cursor-pointer items-start justify-between gap-6 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50/60 dark:bg-zinc-950/40 px-5 py-4">
            <span>
              <span className="block text-base font-semibold text-zinc-900 dark:text-zinc-100">Skip images uploaded in earlier sessions</span>
              <span className="mt-1 block text-sm text-zinc-500 dark:text-zinc-400">
                Use this if the subject set already has images from a previous upload (another session or computer), so
                they aren&rsquo;t uploaded twice. Images uploaded in this session are always skipped.{' '}
                <strong className="text-amber-700 dark:text-amber-400">
                  Slow: every subject of the subject set is listed from Zooniverse first, 100 at a time — minutes for one
                  with tens of thousands.
                </strong>
              </span>
            </span>
            <span className="relative mt-1 inline-flex h-7 w-12 shrink-0">
              <input
                type="checkbox" className="peer sr-only" checked={skipInSubjectSet}
                aria-label="Also skip images uploaded in earlier sessions" onChange={(e) => setSkipInSubjectSet(e.target.checked)}
              />
              <span aria-hidden="true" className="absolute inset-0 rounded-full bg-zinc-300 dark:bg-zinc-700 transition-colors peer-checked:bg-blue-600 peer-focus-visible:ring-2 peer-focus-visible:ring-blue-500" />
              <span aria-hidden="true" className="absolute left-1 top-1 h-5 w-5 rounded-full bg-white transition-transform peer-checked:translate-x-5" />
            </span>
          </label>
        )}

        {confirmation}
        <div className="flex flex-wrap items-end justify-between gap-4">
          <p className="max-w-md text-sm text-zinc-500 dark:text-zinc-400">
            {run && totals
              ? <>
                {run.dryRun && <span className="mr-2 rounded bg-zinc-200 px-1.5 py-0.5 text-xs font-semibold uppercase tracking-wide text-zinc-600 dark:bg-zinc-700 dark:text-zinc-300">Dry run</span>}
                <strong className="text-zinc-900 dark:text-zinc-100">{(totals.uploaded + totals.skipped + totals.failed).toLocaleString()}</strong> of {totals.selected.toLocaleString()}
                {' '}images {verb}{allFetched ? '' : ' so far'}
                <span> · {totals.fetched} of {run.deployments.length} deployments fetched</span>
              </>
              : 'Try a dry run first: it selects the exact images and builds sequences without sending anything.'}
          </p>
          {running && <button type="button" className={btnOutline} onClick={stop}><SmallSpinner />Stop</button>}
          {!running && (
            <div className="flex gap-3">
              <button type="button" className={`${btnOutline} flex items-center gap-2 font-semibold`} onClick={() => start(true)}>
                <Glyph><path d="M7 5l12 7-12 7V5z" /></Glyph>Dry run
              </button>
              <button type="button" className={`${btnPrimary} font-semibold`} disabled={confirming} onClick={() => setConfirming(true)}>
                <Glyph><path d="M12 16V4M7 9l5-5 5 5M4 20h16" /></Glyph>{lastUpload ? 'Upload again' : 'Upload to Zooniverse'}
              </button>
            </div>
          )}
        </div>

        {!run && lastUpload && (
          <p className="mt-3 text-sm text-amber-700 dark:text-amber-400">
            An earlier upload didn&rsquo;t finish
            {lastUpload.finished_at
              ? <> ({(lastUpload.uploaded ?? 0).toLocaleString()} uploaded, {(lastUpload.failed ?? 0).toLocaleString()} failed)</>
              : ' (it was stopped)'}
            . Upload again to continue — images already uploaded are skipped.
          </p>
        )}
        {!run && !lastUpload && lastDryRun && (
          <p className={hintClass}>
            Last dry run ({new Date(lastDryRun.finished_at).toLocaleString()}): {lastDryRun.uploaded.toLocaleString()} images would be
            uploaded, {lastDryRun.failed.toLocaleString()} failed.
          </p>
        )}

        {run && (
          <div className="mt-4">
            <div className="mb-1 flex justify-between text-xs font-semibold text-zinc-700 dark:text-zinc-300">
              <span>Total</span>
              <span>{percent}%</span>
            </div>
            <ProgressBar percent={percent} label="Total" tone="blue" />
          </div>
        )}
        {running && run && (
          <p className={hintClass}>
            Each deployment&rsquo;s images are fetched from {from}, then {run.dryRun
              ? 'each download and upload is simulated — nothing is written to disk or to Zooniverse'
              : 'downloaded and uploaded, a few at a time'}, before the next deployment is fetched.
            {!run.dryRun && ' Stopping keeps what’s already uploaded; uploading again skips it.'}
          </p>
        )}
        {run?.subjectSet && (
          <p className="mt-3 text-sm text-zinc-600 dark:text-zinc-300">
            Subject set <span className="font-mono">{run.subjectSet.name}</span>: {subjectSetText(run)}
          </p>
        )}
        {run?.checking && (
          <div className="mt-3">
            <div className="mb-1 flex justify-between gap-3 text-xs text-zinc-600 dark:text-zinc-300">
              <span className="flex items-center gap-1.5">
                {run.checking.media === undefined ? <SmallSpinner /> : <span className="text-emerald-600">✓</span>}
                {run.checking.media === undefined
                  ? 'Listing the subject set’s subjects, to skip the images already in it…'
                  : `${run.checking.media.toLocaleString()} ${camtrap ? 'of the package’s' : 'Trapper'} images already in the subject set — skipped`}
              </span>
              <span>{run.checking.done.toLocaleString()} of {run.checking.total.toLocaleString()} subjects</span>
            </div>
            <ProgressBar
              percent={run.checking.total ? Math.min(100, Math.round((run.checking.done / run.checking.total) * 100)) : 100}
              label="Subjects listed" tone={run.checking.media === undefined ? 'blue' : 'emerald'}
            />
          </div>
        )}

        {run && (
          <ul className="mt-3 max-h-80 divide-y divide-zinc-200 overflow-auto pr-1 dark:divide-zinc-700">
            {run.deployments.map((d) => <DeploymentRow key={d.deployment_id} d={d} verb={verb} from={from} />)}
          </ul>
        )}
        <div className="mt-3">{failuresTable}</div>
      </div>
      )}
    </section>
  )
}
