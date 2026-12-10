// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import type { ReactNode } from 'react'

/** The head of a part of a form, as the uploader's: its number in a circle (a tick once it has a value), what it is
 * and, under it, what it is for. */
export default function SectionHead({ n, title, description, done = false, htmlFor, summary, onEdit, onCollapse }: {
  /** Its number; none when the part sits inside a step that already has its own: then it has no circle either. */
  n?: number; title: string; description: ReactNode; done?: boolean
  /** Said instead of the description once the part is closed, with a button to open it again. */
  summary?: ReactNode
  onEdit?: () => void
  /** Closes the part into its summary, when it is open and can be closed at will. */
  onCollapse?: () => void
  /** The field it names, for those who can't see the layout. */
  htmlFor?: string
}) {
  return (
    <div className="mb-4 flex items-start gap-3">
      {n !== undefined && (
        <span className={`flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-full text-sm font-bold text-white ${done ? 'bg-emerald-700' : 'bg-blue-600'}`}>
          {done
            ? <svg role="img" aria-label="Done" className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3}><path strokeLinecap="round" strokeLinejoin="round" d="M5 12.5l4.5 4.5L19 7.5" /></svg>
            : n}
        </span>
      )}
      <div className="min-w-0 flex-1">
        <h4 className="min-h-8 text-base font-semibold leading-8 text-zinc-900 dark:text-zinc-100">
          {htmlFor ? <label htmlFor={htmlFor}>{title}</label> : title}
        </h4>
        {summary !== undefined
          ? <div className="-mt-0.5 text-sm text-zinc-600 dark:text-zinc-300">{summary}</div>
          : <p className="-mt-0.5 text-sm text-zinc-500 dark:text-zinc-400">{description}</p>}
      </div>
      {n === undefined && done && (
        // Inside a step that has its own number there is no circle: a tick says the part has its value.
        <svg role="img" aria-label="Done" className="h-5 w-5 mt-1.5 flex-shrink-0 text-emerald-600 dark:text-emerald-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}><path strokeLinecap="round" strokeLinejoin="round" d="M5 12.5l4.5 4.5L19 7.5" /></svg>
      )}
      {summary === undefined && onCollapse && (
        <button type="button" onClick={onCollapse} aria-label={`Collapse ${title}`} title={`Collapse ${title}`}
                className="flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-lg text-zinc-500 hover:bg-zinc-100 hover:text-zinc-900 dark:text-zinc-400 dark:hover:bg-zinc-800 dark:hover:text-zinc-100">
          <svg aria-hidden="true" className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.75}><path strokeLinecap="round" strokeLinejoin="round" d="M6 15l6-6 6 6" /></svg>
        </button>
      )}
      {summary !== undefined && onEdit && (
        <button type="button" onClick={onEdit} aria-label={`Edit ${title}`} title={`Edit ${title}`}
                className="flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-lg text-zinc-500 hover:bg-zinc-100 hover:text-zinc-900 dark:text-zinc-400 dark:hover:bg-zinc-800 dark:hover:text-zinc-100">
          <svg aria-hidden="true" className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.75}><path strokeLinecap="round" strokeLinejoin="round" d="M4 20h4L19 9a2.8 2.8 0 0 0-4-4L4 16v4z" /></svg>
        </button>
      )}
    </div>
  )
}
