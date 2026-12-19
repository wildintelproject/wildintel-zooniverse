// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { useEffect, useState } from 'react'
import { api } from '../api'
import { KIND_LABELS, ReportDetail, STATUS } from '../components/ReportParts'
import { formatDateTime, formatDuration } from '../lib/format'
import type { ReportKind, ReportStatus, ReportSummary } from '../types'

const PAGE = 6
const pill = 'px-3 py-1 text-xs rounded-full border transition-colors'
const rowBtn = 'px-3 h-9 inline-flex items-center gap-1 text-sm border border-zinc-300 dark:border-zinc-600 text-zinc-700 dark:text-zinc-300 rounded-lg hover:bg-zinc-100 dark:hover:bg-zinc-800 transition-colors no-underline cursor-pointer disabled:opacity-50'
const STATES = ['done', 'stopped', 'error'] as const

/** The state of a report: one that says none was cut short before it could. */
const statusOf = (r: ReportSummary) => r.status ?? 'stopped'

/** The headline of a report: what a person looks for first in each kind. */
function headline(r: ReportSummary): string {
  const t = r.totals ?? {}
  const n = (key: string) => (t[key] ?? 0).toLocaleString()
  switch (r.kind) {
    case 'upload': return `${n('uploaded')} uploaded · ${n('skipped')} already there · ${n('failed')} failed`
    case 'export_classifications': return `${n('exported')} exported · ${n('rows')} rows`
    case 'update_metadata': return `${n('updated')} updated · ${n('would_update')} would be · ${n('failed')} failed`
    case 'validation': return `${n('duplicated')} duplicated · ${n('unmatched')} unmatched`
    default: return `${n('downloaded')} downloaded · ${n('failed')} failed`
  }
}

/** What the app has done — image uploads, imports of classifications and the Utils tasks — with the report of each
 * run, as wildintel-uploader's list: filters by kind (and state) with their counts, a search, and a card per report
 * with View, Download and delete. */
export default function ReportsDashboardPage() {
  const [reports, setReports] = useState<ReportSummary[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [query, setQuery] = useState('')
  const [kind, setKind] = useState<ReportKind | 'all'>('all')
  const [status, setStatus] = useState<ReportStatus | 'all'>('all')
  const [shown, setShown] = useState(PAGE)
  const [open, setOpen] = useState<string | null>(null)
  const [confirming, setConfirming] = useState<string | null>(null)
  const [days, setDays] = useState('60')
  const [cleaned, setCleaned] = useState<string | null>(null)

  useEffect(() => {
    api.listReports().then(setReports).catch((e) => setError(e instanceof Error ? e.message : 'Could not read the reports.'))
  }, [])

  const all = reports ?? []
  const needle = query.trim().toLowerCase()
  const matching = all.filter((r) => (kind === 'all' || r.kind === kind) && (status === 'all' || statusOf(r) === status)
    && (!needle || [r.title, formatDateTime(r.created_at)].some((t) => t.toLowerCase().includes(needle))))
  const visible = matching.slice(0, shown)

  async function handleDelete(id: string) {
    try {
      await api.deleteReport(id)
      setReports((list) => (list ?? []).filter((r) => r.id !== id))
      if (open === id) setOpen(null)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not delete the report.')
    } finally {
      setConfirming(null)
    }
  }

  async function handleClean() {
    setError(null)
    try {
      const { deleted } = await api.deleteOldReports(Number(days))
      setCleaned(deleted === 0 ? 'No report was that old.' : `${deleted} report(s) deleted.`)
      setReports(await api.listReports())
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not delete the reports.')
    }
  }

  const pillClass = (on: boolean) => `${pill} ${on ? 'border-blue-500 bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300' : 'border-zinc-300 dark:border-zinc-700 text-zinc-600 dark:text-zinc-400 hover:bg-zinc-100 dark:hover:bg-zinc-800'}`
  const kinds = ['all', ...Object.keys(KIND_LABELS)] as (ReportKind | 'all')[]
  const states = ['all', ...STATES] as (ReportStatus | 'all')[]

  return (
    <div className="py-3 space-y-5">
      <p className="text-zinc-500 dark:text-zinc-400 text-sm leading-relaxed max-w-prose">
        Every image upload, import of classifications and utility leaves a report of what was asked and done, also when it was stopped or failed.
        Open one again, download it, or delete the ones you no longer need.
      </p>
      {error && <p className="text-sm text-red-600 dark:text-red-400">{error}</p>}
      {reports === null && !error && <p className="text-sm text-zinc-500 dark:text-zinc-400">Reading the reports…</p>}
      {reports?.length === 0 && <p className="text-sm text-zinc-500 dark:text-zinc-400">There are no reports yet — they are made when you upload images, import classifications or run a utility.</p>}
      {all.length > 0 && (
        <>
          <div role="group" aria-label="Kind of report" className="flex flex-wrap gap-2">
            {kinds.map((k) => (
              <button key={k} type="button" aria-pressed={kind === k} onClick={() => { setKind(k); setShown(PAGE) }} className={pillClass(kind === k)}>
                {k === 'all' ? 'All' : KIND_LABELS[k]} <span className="opacity-70">{k === 'all' ? all.length : all.filter((r) => r.kind === k).length}</span>
              </button>
            ))}
          </div>
          <div role="group" aria-label="Reports by state" className="flex flex-wrap gap-2">
            {states.map((st) => (
              <button key={st} type="button" aria-pressed={status === st} onClick={() => { setStatus(st); setShown(PAGE) }} className={pillClass(status === st)}>
                {st === 'all' ? 'Any state' : STATUS[st].label} <span className="opacity-70">{st === 'all' ? all.length : all.filter((r) => statusOf(r) === st).length}</span>
              </button>
            ))}
          </div>
          <input type="search" aria-label="Search the reports" placeholder="Search by title or date" value={query} onChange={(e) => { setQuery(e.target.value); setShown(PAGE) }}
                 className="w-full h-11 px-4 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900/60 text-sm" />
        </>
      )}
      {all.length > 0 && matching.length === 0 && <p className="text-sm text-zinc-500 dark:text-zinc-400">No report matches.</p>}
      <ul className="space-y-3">
        {visible.map((r) => (
          <li key={r.id} className="rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900/60 px-5 py-4" aria-label={r.title}>
            <div className="flex items-start justify-between gap-3 flex-wrap">
              <div className="min-w-0">
                <p className="text-sm font-semibold text-zinc-900 dark:text-zinc-100">
                  <span className="mr-2 text-xs font-medium px-1.5 py-0.5 rounded bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-300">{KIND_LABELS[r.kind]}</span>{r.title}
                </p>
                <p className="text-xs text-zinc-500 dark:text-zinc-400 mt-1">
                  {formatDateTime(r.created_at)}{r.finished_at && <> · {formatDuration(new Date(r.finished_at).getTime() - new Date(r.created_at).getTime())}</>}
                  {' · '}<span className={`rounded-full px-2 py-0.5 font-medium ${STATUS[statusOf(r)].tone}`}>{STATUS[statusOf(r)].label}</span>
                </p>
                <p className="text-xs text-zinc-500 dark:text-zinc-400 mt-1">{headline(r)}</p>
              </div>
              <div className="flex gap-2 items-center">
                <button type="button" className={rowBtn} aria-expanded={open === r.id} aria-label={`${open === r.id ? 'Hide' : 'View'} ${r.title}`} onClick={() => setOpen(open === r.id ? null : r.id)}>{open === r.id ? 'Hide' : 'View'}</button>
                <details className="relative">
                  <summary className={`${rowBtn} list-none`}>Download <span aria-hidden="true">▾</span></summary>
                  <div className="absolute right-0 z-10 mt-1 w-28 rounded-lg border border-zinc-200 dark:border-zinc-700 bg-white dark:bg-zinc-900 shadow-lg p-1 flex flex-col">
                    <a className="px-3 py-1.5 text-sm rounded no-underline text-zinc-700 dark:text-zinc-300 hover:bg-zinc-100 dark:hover:bg-zinc-800" href={api.reportUrl(r.id, 'csv')} download aria-label={`Download the CSV of ${r.title}`}>CSV</a>
                    <a className="px-3 py-1.5 text-sm rounded no-underline text-zinc-700 dark:text-zinc-300 hover:bg-zinc-100 dark:hover:bg-zinc-800" href={api.reportUrl(r.id, 'json')} download aria-label={`Download the JSON of ${r.title}`}>JSON</a>
                  </div>
                </details>
                {confirming === r.id
                  ? <button type="button" className="px-3 h-9 text-sm rounded-lg bg-red-600 text-white hover:bg-red-700" onClick={() => handleDelete(r.id)}>Delete it</button>
                  : (
                    <button type="button" aria-label={`Delete ${r.title}`} title="Delete the report" className="w-9 h-9 flex items-center justify-center rounded-lg border border-zinc-300 dark:border-zinc-600 text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-950/30" onClick={() => setConfirming(r.id)}>
                      <svg aria-hidden="true" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M3 6h18" /><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" /><path d="M10 11v6M14 11v6" /><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2" /></svg>
                    </button>
                  )}
              </div>
            </div>
            {open === r.id && <ReportDetail id={r.id} />}
          </li>
        ))}
      </ul>
      {matching.length > visible.length && (
        <div className="flex justify-center">
          <button type="button" className={rowBtn} onClick={() => setShown((n) => n + PAGE)}>Show {matching.length - visible.length} more</button>
        </div>
      )}
      {all.length > 0 && (
        <div className="flex flex-wrap items-center gap-3 text-sm text-zinc-600 dark:text-zinc-300">
          <label htmlFor="reports-days">Delete the reports older than</label>
          <input
            id="reports-days" inputMode="numeric" value={days} onChange={(e) => { setDays(e.target.value); setCleaned(null) }}
            className="w-16 h-9 rounded-lg border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-800 px-2 text-right"
          />
          <span>days</span>
          <button type="button" className={rowBtn} disabled={!/^\d+$/.test(days)} onClick={handleClean}>Delete</button>
          {cleaned && <span className="text-xs text-zinc-500 dark:text-zinc-400" role="status">{cleaned}</span>}
        </div>
      )}
    </div>
  )
}
