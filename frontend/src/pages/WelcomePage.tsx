// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { useState } from 'react'
import { api } from '../api'
import ToolOfWildintel from '../components/ToolOfWildintel'
import { TRAIL_ICONS, useTrail } from '../components/Trail'

interface Props { onStart: () => void }

/** What the application does, as the steps of the wizard it opens, in order. */
const STEPS = [
  { title: 'Choose', description: 'What to do: upload images to Zooniverse, or retrieve the classifications made there' },
  { title: 'Select', description: 'Pick the images from a Trapper collection, by research project, classification project and deployment' },
  { title: 'Filter', description: 'Group them into sequences and choose which images of each one to send' },
  { title: 'Upload', description: 'Send them to a Zooniverse project, as a new subject set' },
  { title: 'Retrieve', description: 'Turn the classifications volunteers made in a workflow into observations for Trapper' },
]

export default function WelcomePage({ onStart }: Props) {
  // the tick that says the page is not shown again: kept in the settings (General), where it is turned on again
  useTrail([{ label: 'Home', icon: TRAIL_ICONS.home }])
  const [hide, setHide] = useState(false)
  const [hideError, setHideError] = useState<string | null>(null)
  async function hideNextTime(hidden: boolean) {
    setHideError(null)
    setHide(hidden)
    try {
      await api.setShowWelcome(!hidden)
    } catch (e) {
      setHide(!hidden)
      setHideError(e instanceof Error ? e.message : 'The setting could not be saved.')
    }
  }
  return (
    <div className="mx-auto max-w-[1100px] px-4 py-10 flex flex-col items-center" style={{ minHeight: 'calc(100vh - 56px)' }}>
      <img src="/logo.png" alt="" aria-hidden="true" width={64} height={64} className="mb-3 h-16 w-16 rounded-2xl" />
      <h1 className="text-2xl font-bold mb-2 text-center">WildINTEL Zooniverse</h1>
      <ToolOfWildintel className="mb-5" />
      <p className="mb-8 max-w-[760px] text-center text-base leading-relaxed text-zinc-500 dark:text-zinc-400">
        Bring the WildINTEL project's camera-trap images to{' '}
        <strong className="font-semibold text-zinc-900 dark:text-zinc-100">Zooniverse</strong>, and its volunteers' work back.
      </p>
      <ol className="grid w-full list-none grid-cols-1 gap-x-8 gap-y-5 p-0 m-0 text-left sm:grid-cols-2 lg:grid-cols-5">
        {STEPS.map((step, i) => (
          <li key={step.title} className="flex items-start gap-3 text-sm text-zinc-500 dark:text-zinc-400">
            <span aria-hidden="true" className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border border-zinc-300 dark:border-zinc-600 text-xs font-semibold text-zinc-600 dark:text-zinc-300">
              {i + 1}
            </span>
            <span><strong className="block font-semibold text-zinc-900 dark:text-zinc-100">{step.title}</strong>{step.description}</span>
          </li>
        ))}
      </ol>
      <button
        type="button"
        className="mt-8 px-6 py-2.5 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors text-base flex items-center gap-2"
        onClick={onStart}
      >
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
          <path d="M12 5v14M5 12h14" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
        Get Started
      </button>
      {/* a tick, to open the next times on what comes after this page */}
      <label className="mt-6 flex cursor-pointer items-center gap-2 text-sm text-zinc-600 dark:text-zinc-400">
        <input type="checkbox" checked={hide} onChange={(e) => void hideNextTime(e.target.checked)} className="h-4 w-4 rounded border-zinc-400" />
        Do not show this page again
      </label>
      {hideError && <p role="alert" className="mt-1 text-xs text-red-600 dark:text-red-400">{hideError}</p>}
    </div>
  )
}
