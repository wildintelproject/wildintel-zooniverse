// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import type { ReactNode } from 'react'

/** The look of a card to choose from — the same as wildintel-uploader's menu. */
// eslint-disable-next-line react-refresh/only-export-components
export const taskCard = 'rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900/60 transition-colors hover:border-blue-500 dark:hover:border-blue-500 cursor-pointer'

/** A line icon (24×24, stroke) in the colour of the text, from the paths it is drawn with. */
export const LineIcon = ({ children, size = 18 }: { children: ReactNode; size?: number }) => (
  <svg aria-hidden="true" viewBox="0 0 24 24" width={size} height={size} fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">{children}</svg>
)

export const ArrowIcon = () => <LineIcon size={16}><path d="M5 12h14M13 6l6 6-6 6" /></LineIcon>

/** A utility: its line icon in a rounded tile and an arrow, and under them its title and description. */
export function UtilityCard({ icon, title, description, onClick }: { icon: ReactNode; title: string; description: string; onClick: () => void }) {
  return (
    <button type="button" onClick={onClick} className={`${taskCard} flex flex-col items-stretch gap-4 p-5 text-left focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-500`}>
      <span className="flex items-center justify-between">
        <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-100 text-blue-700 dark:bg-blue-950 dark:text-blue-300"><LineIcon size={20}>{icon}</LineIcon></span>
        <span className="text-zinc-500 dark:text-zinc-400"><ArrowIcon /></span>
      </span>
      <span>
        <strong className="block text-base text-zinc-900 dark:text-zinc-100">{title}</strong>
        <span className="mt-1 block text-sm leading-relaxed text-zinc-500 dark:text-zinc-400">{description}</span>
      </span>
    </button>
  )
}

/** A task of the menu: the step of the work it is in a tab behind its icon, its title with a subtitle under it, and under
 * both a longer description. */
export default function TaskCard({ number, icon, title, subtitle, description, onClick }: {
  number: number; icon: ReactNode; title: string; subtitle: string; description: string; onClick: () => void
}) {
  return (
    <button type="button" onClick={onClick} className={`${taskCard} flex flex-col items-stretch gap-4 p-5 text-left`}>
      <span className="flex items-center gap-3">
        <span className="relative flex shrink-0 items-center">
          <span aria-hidden="true" data-testid="task-step" className="flex h-8 w-9 items-center justify-center rounded-lg bg-blue-600 text-sm font-semibold text-white dark:bg-blue-700">{number}</span>
          <span className="-ml-2 flex h-10 w-10 items-center justify-center rounded-xl bg-blue-100 text-blue-700 ring-2 ring-zinc-50 dark:bg-blue-950 dark:text-blue-300 dark:ring-zinc-900"><LineIcon size={20}>{icon}</LineIcon></span>
        </span>
        <span className="min-w-0 flex-1">
          <strong className="block text-base text-zinc-900 dark:text-zinc-100">{title}</strong>
          <span className="block text-sm text-zinc-500 dark:text-zinc-400">{subtitle}</span>
        </span>
        <span className="text-zinc-500 dark:text-zinc-400"><ArrowIcon /></span>
      </span>
      <span className="text-base leading-relaxed text-zinc-700 dark:text-zinc-300">{description}</span>
    </button>
  )
}
