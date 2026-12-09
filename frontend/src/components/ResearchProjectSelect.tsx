// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { useEffect, useRef, useState } from 'react'
import { api } from '../api'
import { usePreferences } from '../lib/preferences'
import type { ResearchProject } from '../types'

const BLANK = { url: '', username: '', password: '' }

const label = (p: ResearchProject) => (p.acronym && p.acronym !== p.name ? `${p.acronym} — ${p.name}` : p.name)

/** The research project the app works on — the default one —, in the header: it says which, and lists the account's
 * to change it. Nothing without a Trapper account, or when its projects can't be read. */
export default function ResearchProjectSelect() {
  const { defaultResearchProject, trapperConfigured, reload } = usePreferences()
  const [projects, setProjects] = useState<ResearchProject[] | null>(null)
  const [open, setOpen] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const box = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!trapperConfigured) { setProjects(null); return }
    let cancelled = false
    api.trapperResearchProjects(BLANK)
      .then(({ results }) => { if (!cancelled) setProjects(results) })
      .catch(() => { if (!cancelled) setProjects(null) })
    return () => { cancelled = true }
  }, [trapperConfigured])

  useEffect(() => {
    if (!open) return
    const close = (e: MouseEvent | KeyboardEvent) => {
      if (e instanceof KeyboardEvent) { if (e.key === 'Escape') setOpen(false); return }
      if (box.current && !box.current.contains(e.target as Node)) setOpen(false)
    }
    document.addEventListener('mousedown', close)
    document.addEventListener('keydown', close)
    return () => {
      document.removeEventListener('mousedown', close)
      document.removeEventListener('keydown', close)
    }
  }, [open])

  async function choose(pk: number | null) {
    setError(null)
    if (pk === defaultResearchProject) { setOpen(false); return }
    try {
      await api.setDefaultResearchProject(pk)
      reload?.()
      setOpen(false)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'The research project could not be changed.')
    }
  }

  if (!trapperConfigured || projects === null) return null
  const current = projects.find((p) => p.pk === defaultResearchProject)
  return (
    <div ref={box} className="relative">
      <button
        type="button" aria-haspopup="listbox" aria-expanded={open} aria-label="Default research project" title="Change the research project"
        onClick={() => setOpen((o) => !o)}
        className="flex max-w-[28rem] items-center gap-2 px-3 py-1.5 text-sm border border-zinc-300 dark:border-zinc-600 rounded hover:bg-zinc-100 dark:hover:bg-zinc-800 text-zinc-700 dark:text-zinc-300 transition-colors"
      >
        <span className="truncate">
          {current
            ? <>Research project: <span className="font-semibold text-zinc-900 dark:text-zinc-100">{current.acronym || current.name}</span></>
            : <span className="text-amber-700 dark:text-amber-400">No research project</span>}
        </span>
        <svg aria-hidden="true" viewBox="0 0 24 24" className="h-4 w-4 shrink-0 fill-none stroke-current" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M6 9l6 6 6-6" /></svg>
      </button>
      {open && (
        <ul role="listbox" aria-label="Research projects" className="absolute right-0 z-30 mt-1 min-w-full max-h-72 overflow-y-auto rounded border border-zinc-300 dark:border-zinc-600 bg-white dark:bg-zinc-900 py-1 shadow-lg">
          {projects.length === 0 && <li className="px-3 py-1.5 text-sm text-zinc-500 dark:text-zinc-400">No research projects found.</li>}
          {projects.map((p) => {
            const selected = p.pk === defaultResearchProject
            return (
              <li
                key={p.pk} role="option" aria-selected={selected} tabIndex={0}
                className={`cursor-pointer whitespace-nowrap px-3 py-1.5 text-sm text-zinc-700 dark:text-zinc-300 hover:bg-zinc-100 dark:hover:bg-zinc-800 ${selected ? 'font-semibold' : ''}`}
                onClick={() => void choose(p.pk)}
                onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); void choose(p.pk) } }}
              >
                {selected ? '✓ ' : ''}{label(p)}
              </li>
            )
          })}
          {defaultResearchProject !== null && (
            <li role="presentation" className="mt-1 border-t border-zinc-200 dark:border-zinc-700 pt-1">
              <button type="button" onClick={() => void choose(null)} className="w-full px-3 py-1.5 text-left text-sm text-zinc-500 dark:text-zinc-400 hover:bg-zinc-100 dark:hover:bg-zinc-800">
                No default — choose each time
              </button>
            </li>
          )}
          {error && <li role="alert" className="px-3 py-1.5 text-sm text-red-600 dark:text-red-400">{error}</li>}
        </ul>
      )}
    </div>
  )
}
