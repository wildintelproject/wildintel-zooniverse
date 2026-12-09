// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import type { KeyboardEvent as ReactKeyboardEvent, ReactNode } from 'react'

/** A line icon. */
export function Icon({ path, className }: { path: ReactNode; className: string }) {
  return <svg aria-hidden="true" viewBox="0 0 24 24" className={`${className} fill-none stroke-current`} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">{path}</svg>
}

/** The page numbers to show: the first two, the one before and after the current, and the last, with gaps. */
export function pageNumbers(current: number, pages: number): (number | null)[] {
  const wanted = new Set([1, 2, current - 1, current, current + 1, pages].filter((n) => n >= 1 && n <= pages))
  const sorted = [...wanted].sort((a, b) => a - b)
  return sorted.flatMap((n, i) => (i > 0 && n - sorted[i - 1] > 1 ? [null, n] : [n]))
}

/** The panel that holds the search, the filters, the table and its foot, as one. */
export function TableCard({ label, children }: { label: string; children: ReactNode }) {
  return <section aria-label={label} className="overflow-hidden rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 shadow-xl">{children}</section>
}

/** A choice of the toolbar of a table: a select with its options — `all` is the text of the one that keeps everything, none (null) when one of the options is always picked, as in Group by. */
export interface ToolbarChoice { label: string; value: string; onChange: (value: string) => void; options: { value: string; label: string }[]; all?: string | null }

/** The search of the table, a choice among a few of what to show (the status, the uploader), and the button that puts all the filters back. */
export function TableToolbar({ searchLabel, placeholder, text, onText, choice, extra, trailing, onReset, onSearchFocus, onSearchBlur, onSearchKeyDown }: {
  searchLabel: string; placeholder: string; text: string; onText: (text: string) => void
  /** One or several choices, each a select beside the others. */
  choice?: ToolbarChoice | ToolbarChoice[]
  /** Something more beside the choices, before the reset button — the buttons of the view, for one. */
  extra?: ReactNode
  /** Something at the right of the reset button — the button that changes the view, for one. */
  trailing?: ReactNode
  onReset: () => void
  /** What the search field does when it takes the focus, loses it or has a key pressed — to open a list under it, for one. */
  onSearchFocus?: () => void; onSearchBlur?: () => void; onSearchKeyDown?: (event: ReactKeyboardEvent<HTMLInputElement>) => void
}) {
  const choices = choice === undefined ? [] : Array.isArray(choice) ? choice : [choice]
  return (
    <div role="search" className="flex flex-col items-stretch justify-between gap-3 border-b border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-800/50 p-4 md:flex-row md:items-center">
      <div className="relative min-w-[14rem] flex-1">
        <span aria-hidden="true" className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-zinc-400"><Icon path={<><circle cx="11" cy="11" r="7" /><path d="M20 20l-3.5-3.5" /></>} className="h-3.5 w-3.5" /></span>
        <input aria-label={searchLabel} className="w-full rounded-xl border border-zinc-300 dark:border-zinc-700/80 bg-white dark:bg-zinc-950 py-2 pl-9 pr-8 text-xs text-zinc-900 dark:text-zinc-200 placeholder-zinc-500 transition focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500" placeholder={placeholder} value={text} onChange={(e) => onText(e.target.value)} onFocus={onSearchFocus} onBlur={onSearchBlur} onKeyDown={onSearchKeyDown} />
        {text && (
          <button type="button" aria-label="Clear the search" className="absolute right-3 top-1/2 -translate-y-1/2 text-zinc-500 hover:text-zinc-700 dark:hover:text-zinc-300" onClick={() => onText('')}>
            <Icon path={<path d="M6 6l12 12M18 6L6 18" />} className="h-3.5 w-3.5" />
          </button>
        )}
      </div>
      <div className="flex items-center gap-3">
        {choices.map((c) => (
          <label key={c.label} className="flex items-center gap-2 text-xs font-medium text-zinc-500 dark:text-zinc-400">{c.label}
            <select aria-label={c.label} className="cursor-pointer rounded-xl border border-zinc-300 dark:border-zinc-700/80 bg-white dark:bg-zinc-950 px-3 py-2 text-xs text-zinc-900 dark:text-zinc-200 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500" value={c.value} onChange={(e) => c.onChange(e.target.value)}>
              {c.all !== null && <option value="">{c.all ?? 'All'}</option>}
              {c.options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
            </select>
          </label>
        ))}
        {extra}
        <button type="button" title="Reset the filters" aria-label="Reset the filters" className="flex items-center gap-1 rounded-xl border border-zinc-300 dark:border-zinc-700 bg-zinc-100 dark:bg-zinc-800 px-3 py-2 text-xs text-zinc-700 dark:text-zinc-300 transition hover:bg-zinc-200 dark:hover:bg-zinc-700" onClick={onReset}>
          <Icon path={<><path d="M21 12a9 9 0 11-3-6.700" /><path d="M21 4v5h-5" /></>} className="h-3 w-3" />
          <span className="hidden sm:inline">Reset</span>
        </button>
        {trailing}
      </div>
    </div>
  )
}

/** The line under the search that says which filters are on, and how many of the rows match. */
export function ActiveFilters({ filters, summary }: { filters: { label: string; tone: 'blue' | 'green' }[]; summary: string }) {
  return (
    <div aria-label="Active filters" className="flex flex-wrap items-center justify-between gap-2 border-b border-zinc-200 dark:border-zinc-800 bg-blue-50/60 dark:bg-blue-950/20 px-4 py-2 text-xs text-blue-700 dark:text-blue-300">
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-medium">Active filters:</span>
        {filters.map((f) => (
          <span key={f.label} className={f.tone === 'blue'
            ? 'rounded-md border border-blue-300/60 dark:border-blue-700/50 bg-blue-100 dark:bg-blue-900/50 px-2 py-0.5 text-[11px] text-blue-800 dark:text-blue-200'
            : 'rounded-md border border-emerald-300/60 dark:border-emerald-700/50 bg-emerald-50 dark:bg-emerald-950 px-2 py-0.5 text-[11px] text-emerald-700 dark:text-emerald-300'}>{f.label}</span>
        ))}
      </div>
      <span className="font-normal text-zinc-500 dark:text-zinc-400">{summary}</span>
    </div>
  )
}

/** The foot of the table: which rows are shown and the pages. */
export function TableFooter({ from, to, total, noun, page, pages, onPage }: { from: number; to: number; total: number; noun: string; page: number; pages: number; onPage: (page: number) => void }) {
  const flat = 'rounded bg-zinc-200 dark:bg-zinc-800 px-2.5 py-1 text-zinc-700 dark:text-zinc-300 hover:bg-zinc-300 dark:hover:bg-zinc-700 disabled:cursor-not-allowed disabled:opacity-40'
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 border-t border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-950/50 px-4 py-3 text-xs text-zinc-500 dark:text-zinc-400">
      <span role="status">Showing {from}–{to} of {total} {noun}</span>
      {pages > 1 && <nav className="flex items-center gap-2" aria-label="Pages">
        <button type="button" className={flat} aria-label="Previous page" disabled={page === 1} onClick={() => onPage(page - 1)}>‹ Prev</button>
        {pageNumbers(page, pages).map((n, i) => n === null
          ? <span key={`gap${i}`} className="px-1 text-zinc-400">…</span>
          : <button key={n} type="button" aria-label={`Page ${n}`} aria-current={n === page ? 'page' : undefined} onClick={() => onPage(n)}
                    className={`rounded px-2.5 py-0.5 ${n === page ? 'border border-blue-500/30 bg-blue-600/20 text-blue-700 dark:text-blue-300' : 'border border-zinc-300 dark:border-zinc-700 text-zinc-700 dark:text-zinc-300 hover:bg-zinc-200 dark:hover:bg-zinc-800'}`}>{n}</button>)}
        <button type="button" className={flat} aria-label="Next page" disabled={page === pages} onClick={() => onPage(page + 1)}>Next ›</button>
      </nav>}
    </div>
  )
}

/** The classes of the table of a dashboard. */
export const TABLE = {
  table: 'w-full border-collapse text-sm',
  head: 'border-b border-zinc-200 dark:border-zinc-800 bg-zinc-100/80 dark:bg-zinc-950/60 text-xs uppercase tracking-wider text-zinc-500 dark:text-zinc-400',
  th: 'px-4 py-3 text-left font-semibold',
  body: 'divide-y divide-zinc-200 dark:divide-zinc-800/60 font-medium',
  cell: 'px-4 py-3',
  row: (selected: boolean) => `transition-colors ${selected ? 'bg-blue-50/70 dark:bg-zinc-800/50' : 'hover:bg-zinc-100/70 dark:hover:bg-zinc-800/60'}`,
}
