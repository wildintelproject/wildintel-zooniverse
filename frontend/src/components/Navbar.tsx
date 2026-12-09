// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import LanguageButton from './LanguageButton'
import ResearchProjectSelect from './ResearchProjectSelect'
import { TRAIL_ICONS, useCurrentTrail } from './Trail'
import { WildintelIcon } from './WildintelMark'

interface Props {
  version: string | null
  /** Opens the settings page. */
  onOpenSettings: () => void
  settingsOpen: boolean
  /** Back to the first page — what clicking the app's logo does. */
  onHome?: () => void
}

/** The published documentation (docs/, see mkdocs.yml's site_url). */
export const DOCS_URL = 'https://wildintelproject.github.io/wildintel-zooniverse/'

const btnOutline = 'px-3 py-1.5 text-sm border border-zinc-300 dark:border-zinc-600 rounded hover:bg-zinc-100 dark:hover:bg-zinc-800 text-zinc-700 dark:text-zinc-300 transition-colors'

export default function Navbar({ version, onOpenSettings, settingsOpen, onHome }: Props) {
  const { t } = useTranslation()
  const pageTrail = useCurrentTrail()
  // The settings are shown over the page, which stays where it was: their path replaces its own.
  const steps = settingsOpen
    ? [{ label: 'Home' }, { label: 'Settings', icon: TRAIL_ICONS.settings }]
    : pageTrail?.steps
  const [dark, setDark] = useState(true)

  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark)
  }, [dark])

  return (
    <nav className="border-b border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 print:hidden">
      <div className="max-w-screen-2xl mx-auto px-4 py-2 flex items-center gap-3">
        <WildintelIcon size={48} />
        <button type="button" aria-label={t('navbar.home')} title={t('navbar.home')} onClick={onHome}
                className="flex h-12 w-12 shrink-0 overflow-hidden rounded-xl hover:opacity-80 transition-opacity">
          <img src="/logo.png" alt="" width={48} height={48} className="h-full w-full" />
        </button>
        <div className="min-w-0 flex-1 flex flex-col justify-center gap-0.5">
          <div className="flex items-center gap-2">
            <span className="font-bold text-zinc-900 dark:text-zinc-100 text-lg leading-tight">WildINTEL Zooniverse</span>
            {version && (
              <span className="rounded-full bg-cyan-100 dark:bg-cyan-950 px-2 py-0.5 text-xs font-mono text-cyan-700 dark:text-cyan-300">v{version}</span>
            )}
          </div>
          {steps && (
            <nav aria-label={t('navbar.youAreHere')} className="flex min-w-0 items-center gap-1.5 text-sm text-zinc-500 dark:text-zinc-400">
              {steps.map((step, i) => {
                const last = i === steps.length - 1
                return (
                  <span key={`${i}-${step.label}`} className="flex shrink-0 items-center gap-1.5">
                    {i > 0 && <span aria-hidden="true">›</span>}
                    {last
                      ? (
                        <span aria-current="page" className="inline-flex items-center gap-2 rounded-full border border-emerald-600/60 dark:border-emerald-500/50 bg-emerald-100 dark:bg-emerald-950/60 px-3 py-1 font-medium text-zinc-900 dark:text-zinc-100">
                          {step.icon && (
                            <svg aria-hidden="true" viewBox="0 0 24 24" className="h-4 w-4 fill-none stroke-current text-emerald-600 dark:text-emerald-400" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">{step.icon}</svg>
                          )}
                          {step.label}
                        </span>
                      )
                      // Home is always pressable, with the header's own handler: it is the current one.
                      : i === 0
                        ? <button type="button" className="underline underline-offset-2 hover:text-zinc-900 dark:hover:text-zinc-100" onClick={onHome}>{step.label}</button>
                        : <span>{step.label}</span>}
                  </span>
                )
              })}
              {!settingsOpen && pageTrail?.description && (
                <span className="hidden min-w-0 truncate lg:inline" title={pageTrail.description}>— {pageTrail.description}</span>
              )}
            </nav>
          )}
        </div>

        <div className="flex shrink-0 items-center gap-2">
          <ResearchProjectSelect />
          <a
            className={`${btnOutline} no-underline`}
            href={DOCS_URL} target="_blank" rel="noopener noreferrer"
            title={t('navbar.helpTitle')}
          >
            ? {t('navbar.help')}
          </a>
          <LanguageButton />
          <button
            className={`${btnOutline} ${settingsOpen ? 'bg-zinc-100 dark:bg-zinc-800' : ''}`}
            title={t('navbar.settings')} aria-label={t('navbar.settings')} aria-pressed={settingsOpen}
            onClick={onOpenSettings}
          >
            ⚙️
          </button>
          <button
            className={btnOutline}
            title={dark ? t('navbar.toLight') : t('navbar.toDark')}
            onClick={() => setDark(d => !d)}
          >
            {dark ? '☀️' : '🌙'}
          </button>
        </div>
      </div>
    </nav>
  )
}
