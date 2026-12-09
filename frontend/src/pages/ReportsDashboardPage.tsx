// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { Fragment, useEffect, useMemo, useState } from 'react'
import { api } from '../api'
import { KIND_LABELS, ReportDetail, STATUS } from '../components/ReportParts'
import { ActiveFilters, TABLE, TableCard, TableFooter, TableToolbar } from '../components/TablePieces'
import { formatDateTime, formatDuration } from '../lib/format'
import type { ReportKind, ReportSummary } from '../types'

const PAGE_SIZE = 10
const btnOutline = 'px-3 py-1.5 text-xs border border-zinc-300 dark:border-zinc-600 text-zinc-700 dark:text-zinc-300 rounded-lg hover:bg-zinc-100 dark:hover:bg-zinc-700 transition-colors disabled:opacity-50 no-underline'
const STATES = ['done', 'stopped', 'error'] as const

/** The headline of a report: what a person looks for first in each kind. */
function headline(r: ReportSummary): string {
  const t = r.totals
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
 * run: cards that count them by state, a table to search and filter, and a row that opens to the report. */
export default function ReportsDashboardPage({ onBack }: { onBack: () => void }) {
  const [reports, setReports] = useState<ReportSummary[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [text, setText] = useState('')
  const [kind, setKind] = useState('')
  const [status, setStatus] = useState('')
  const [page, setPage] = useState(1)
  const [open, setOpen] = useState<string | null>(null)
  const [confirming, setConfirming] = useState<string | null>(null)
  const [days, setDays] = useState('60')
  const [cleaned, setCleaned] = useState<string | null>(null)

  useEffect(() => {
    api.listReports().then(setReports).catch((e) => setError(e instanceof Error ? e.message : 'Could not read the reports.'))
  }, [])

  const filtered = useMemo(() => (reports ?? []).filter((r) => (
    (!kind || r.kind === kind) && (!status || r.status === status) && (!text || r.title.toLowerCase().includes(text.toLowerCase()))
  )), [reports, kind, status, text])
  const pages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE))
  const current = Math.min(page, pages)
  const shown = filtered.slice((current - 1) * PAGE_SIZE, current * PAGE_SIZE)
  const active = [
    ...(kind ? [{ label: KIND_LABELS[kind as ReportKind], tone: 'blue' as const }] : []),
    ...(status ? [{ label: STATUS[status as ReportSummary['status']].label, tone: 'green' as const }] : []),
    ...(text ? [{ label: `“${text}”`, tone: 'blue' as const }] : []),
  ]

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

  const reset = () => { setText(''); setKind(''); setStatus(''); setPage(1) }
  const filter = (set: (v: string) => void) => (v: string) => { set(v); setPage(1) }

  return (
    <div>
      {error && <p className="mb-3 text-sm text-red-600 dark:text-red-400">{error}</p>}
      {reports === null && !error && <p className="text-sm text-zinc-500 dark:text-zinc-400">Reading the reports…</p>}
      {reports !== null && (
        <>
          <div className="mb-5 grid grid-cols-1 gap-3 sm:grid-cols-3" role="group" aria-label="Reports by state">
            {STATES.map((s) => {
              const count = reports.filter((r) => r.status === s).length
              return (
                <button key={s} type="button" aria-pressed={status === s} onClick={() => filter(setStatus)(status === s ? '' : s)}
                  className={`rounded-2xl border p-4 text-left transition-colors ${status === s ? 'border-blue-500 bg-blue-50 dark:bg-blue-950/30' : 'border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 hover:bg-zinc-50 dark:hover:bg-zinc-800/60'}`}>
                  <span className="block text-2xl font-semibold text-zinc-900 dark:text-zinc-100">{count.toLocaleString()}</span>
                  <span className={`mt-1 inline-block rounded-full px-2 py-0.5 text-xs font-medium ${STATUS[s].tone}`}>{STATUS[s].label}</span>
                </button>
              )
            })}
          </div>
          <TableCard label="Reports">
            <TableToolbar
              searchLabel="Search the reports" placeholder="Search by title…" text={text} onText={filter(setText)} onReset={reset}
              choice={{ label: 'Kind', value: kind, onChange: filter(setKind), options: Object.entries(KIND_LABELS).map(([value, label]) => ({ value, label })) }}
            />
            {active.length > 0 && <ActiveFilters filters={active} summary={`${filtered.length} of ${reports.length} reports`} />}
            {filtered.length === 0 ? (
              <p className="px-4 py-8 text-center text-sm text-zinc-500 dark:text-zinc-400">
                {reports.length === 0 ? 'There are no reports yet — they are made when you upload images, import classifications or run a utility.' : 'No report matches.'}
              </p>
            ) : (
              <div className="overflow-x-auto">
                <table className={TABLE.table}>
                  <thead className={TABLE.head}>
                    <tr><th className={TABLE.th}>Report</th><th className={TABLE.th}>Status</th><th className={TABLE.th}>When</th><th className={TABLE.th}>Result</th><th className={TABLE.th}><span className="sr-only">Actions</span></th></tr>
                  </thead>
                  <tbody className={TABLE.body}>
                    {shown.map((r) => (
                      <Fragment key={r.id}>
                        <tr className={TABLE.row(open === r.id)}>
                          <td className={TABLE.cell}>
                            <span className="mr-2 rounded bg-zinc-100 dark:bg-zinc-800 px-1.5 py-0.5 text-xs text-zinc-600 dark:text-zinc-300">{KIND_LABELS[r.kind]}</span>
                            {r.title}
                          </td>
                          <td className={TABLE.cell}><span className={`rounded-full px-2 py-0.5 text-xs font-medium ${STATUS[r.status].tone}`}>{STATUS[r.status].label}</span></td>
                          <td className={`${TABLE.cell} text-xs text-zinc-500 dark:text-zinc-400`}>
                            {formatDateTime(r.created_at)}{r.finished_at && <> · {formatDuration(new Date(r.finished_at).getTime() - new Date(r.created_at).getTime())}</>}
                          </td>
                          <td className={`${TABLE.cell} text-xs`}>{headline(r)}</td>
                          <td className={`${TABLE.cell} whitespace-nowrap text-right`}>
                            <div className="flex justify-end gap-2">
                              <button type="button" className={btnOutline} aria-expanded={open === r.id} aria-label={`${open === r.id ? 'Hide' : 'Open'} ${r.title}`} onClick={() => setOpen(open === r.id ? null : r.id)}>{open === r.id ? 'Hide' : 'Open'}</button>
                              <a className={btnOutline} href={api.reportUrl(r.id, 'csv')} download aria-label={`Download the CSV of ${r.title}`}>CSV</a>
                              <a className={btnOutline} href={api.reportUrl(r.id, 'json')} download aria-label={`Download the JSON of ${r.title}`}>JSON</a>
                              {confirming === r.id
                                ? <button type="button" className="rounded-lg bg-red-600 px-3 py-1.5 text-xs text-white hover:bg-red-700" onClick={() => handleDelete(r.id)}>Delete it</button>
                                : <button type="button" className={btnOutline} aria-label={`Delete ${r.title}`} onClick={() => setConfirming(r.id)}>Delete</button>}
                            </div>
                          </td>
                        </tr>
                        {open === r.id && <tr><td colSpan={5} className="bg-zinc-50 dark:bg-zinc-950/40 px-4 pb-4"><ReportDetail id={r.id} /></td></tr>}
                      </Fragment>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            {filtered.length > 0 && <TableFooter from={(current - 1) * PAGE_SIZE + 1} to={(current - 1) * PAGE_SIZE + shown.length} total={filtered.length} noun="reports" page={current} pages={pages} onPage={setPage} />}
          </TableCard>
          {reports.length > 0 && (
            <div className="mt-5 flex flex-wrap items-center gap-3 text-sm text-zinc-600 dark:text-zinc-300">
              <label htmlFor="reports-days">Delete the reports older than</label>
              <input
                id="reports-days" inputMode="numeric" value={days} onChange={(e) => { setDays(e.target.value); setCleaned(null) }}
                className="w-16 rounded border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-800 px-2 py-1 text-right"
              />
              <span>days</span>
              <button type="button" className={btnOutline} disabled={!/^\d+$/.test(days)} onClick={handleClean}>Delete</button>
              {cleaned && <span className="text-xs text-zinc-500 dark:text-zinc-400" role="status">{cleaned}</span>}
            </div>
          )}
        </>
      )}
      <div className="mt-8"><button type="button" className={btnOutline} onClick={onBack}>Back</button></div>
    </div>
  )
}
