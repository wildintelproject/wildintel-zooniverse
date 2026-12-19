// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { useEffect, useState } from 'react'
import { api } from '../api'
import type { Report, ReportKind, ReportStatus } from '../types'

/** Rows of a report's entries shown — the downloads have all of them. */
const SHOWN_ENTRIES = 200

export const KIND_LABELS: Record<ReportKind, string> = {
  upload: 'Image upload', update_metadata: 'Update metadata', validation: 'Validation', download_subject_sets: 'Download', export_classifications: 'Export',
}

export const STATUS: Record<ReportStatus, { label: string; tone: string }> = {
  done: { label: 'Completed', tone: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-400' },
  stopped: { label: 'Stopped', tone: 'bg-amber-100 text-amber-700 dark:bg-amber-900/40 dark:text-amber-300' },
  error: { label: 'Error', tone: 'bg-red-100 text-red-700 dark:bg-red-900/40 dark:text-red-400' },
}

const label = (key: string) => key.replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase())

function cell(value: unknown): string {
  if (value === null || value === undefined || value === '') return '—'
  if (Array.isArray(value)) return value.join(', ')
  return typeof value === 'number' ? value.toLocaleString() : String(value)
}

/** One report, in full: what was asked, the counts, where the files went and the rows it kept. */
export function ReportDetail({ id }: { id: string }) {
  const [report, setReport] = useState<Report | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api.getReport(id).then(setReport).catch((e) => setError(e instanceof Error ? e.message : 'Could not read the report.'))
  }, [id])

  if (error) return <p className="text-sm text-red-600 dark:text-red-400 mt-3">{error}</p>
  if (!report) return <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-3">Reading the report…</p>

  const columns = report.entries.reduce<string[]>((cols, e) => [...cols, ...Object.keys(e).filter((k) => !cols.includes(k))], [])
  const shown = report.entries.slice(0, SHOWN_ENTRIES)
  return (
    <div className="mt-4 space-y-4">
      {report.error && <p className="text-sm text-red-600 dark:text-red-400">{report.error}</p>}
      <dl className="grid grid-cols-[max-content_1fr] gap-x-4 gap-y-1 text-xs">
        {Object.entries(report.parameters).map(([key, value]) => (
          <div key={key} className="contents">
            <dt className="text-zinc-500 dark:text-zinc-400">{label(key)}</dt>
            <dd className="text-zinc-800 dark:text-zinc-200 break-all">{cell(value)}</dd>
          </div>
        ))}
        {Object.entries(report.outputs).map(([key, value]) => (
          <div key={key} className="contents">
            <dt className="text-zinc-500 dark:text-zinc-400">{label(key)}</dt>
            <dd className="font-mono text-zinc-800 dark:text-zinc-200 break-all">{value}</dd>
          </div>
        ))}
      </dl>
      {Object.keys(report.totals ?? {}).length > 0 && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
          {Object.entries(report.totals ?? {}).map(([key, value]) => (
            <div key={key} className="p-2.5 rounded-lg border border-zinc-200 dark:border-zinc-700">
              <div className="text-lg font-semibold text-zinc-900 dark:text-zinc-100">{value.toLocaleString()}</div>
              <div className="text-xs text-zinc-500 dark:text-zinc-400">{label(key)}</div>
            </div>
          ))}
        </div>
      )}
      {shown.length > 0 && (
        <div>
          <p className="text-xs text-zinc-500 dark:text-zinc-400 mb-1">
            {(report.entries_total ?? shown.length) > shown.length
              ? `The first ${shown.length.toLocaleString()} of ${(report.entries_total ?? shown.length).toLocaleString()} rows — the downloads keep ${report.entries.length.toLocaleString()}`
              : `${shown.length.toLocaleString()} row(s)`}
          </p>
          <div className="max-h-96 overflow-auto rounded-lg border border-zinc-200 dark:border-zinc-700">
            <table className="w-full text-xs">
              <thead className="text-zinc-500 dark:text-zinc-400 text-left sticky top-0 bg-white dark:bg-zinc-900">
                <tr>{columns.map((c) => <th key={c} className="py-1.5 px-2 font-medium">{label(c)}</th>)}</tr>
              </thead>
              <tbody className="divide-y divide-zinc-200 dark:divide-zinc-700">
                {shown.map((entry, i) => (
                  <tr key={i}>{columns.map((c) => <td key={c} className="py-1 px-2 font-mono align-top break-all">{cell(entry[c])}</td>)}</tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
