// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import type { ReactNode } from 'react'

/** The space of every page around what it says — the same as wildintel-uploader's: the same distance from the
 * header of the application, and the same sides. */
// eslint-disable-next-line react-refresh/only-export-components
export const PAGE_CLASS = 'mx-auto max-w-[1100px] px-4 py-8'

/** The title of a page, the same in all of them: 22 px, semibold, what it says under it, its buttons at the right and a subtle line under them all. */
export function PageTitle({ title, description, actions, label = 'Page actions' }: { title: string; description?: ReactNode; actions?: ReactNode; label?: string }) {
  return (
    <header className="mb-6 flex flex-wrap items-center justify-between gap-3 border-b border-zinc-200/70 dark:border-zinc-800/80 pb-4">
      <div className="min-w-0">
        <h1 className="text-[22px] font-semibold leading-snug">{title}</h1>
        {description && <p className="max-w-3xl text-sm text-zinc-500 dark:text-zinc-400">{description}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center justify-end gap-2" role="group" aria-label={label}>{actions}</div>}
    </header>
  )
}

/** The title of the step a wizard is on, under its progress bar — as wildintel-uploader's: what it is, what it is for, and a line under both. */
export function StepHeading({ title, description }: { title: string; description?: ReactNode }) {
  return (
    <div className="mb-6">
      <h2 className="mb-1 text-lg font-semibold text-zinc-900 dark:text-zinc-100">{title}</h2>
      {description && <p className="mb-4 text-sm text-zinc-500 dark:text-zinc-400">{description}</p>}
      <div className="border-t border-zinc-200 dark:border-zinc-700" />
    </div>
  )
}
