// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { useState } from 'react'
import { api } from '../api'
import { PAGE_CLASS, PageTitle } from '../components/PageBar'
import { TRAIL_ICONS, usePageTrail } from '../components/Trail'
import { formatDateTime } from '../lib/format'
import { isCamtrap } from '../types'
import type { SessionSummary } from '../types'

interface Props {
  sessions: SessionSummary[]
  /** Resumes `session` — the caller mounts a WizardPage with it. */
  onResume: (session: SessionSummary) => void
  /** Called once `session` is already deleted on the backend. */
  onDiscarded: (taskId: string) => void
  /** Leaves this screen to start a new run instead — the sessions are kept,
   * and offered again next time the app starts. */
  onSkip: () => void
}

const TASK_TITLES: Record<string, string> = { upload: 'Upload to Zooniverse', download: 'Retrieve classifications' }

const btnOutline = 'px-4 py-2 text-sm border border-zinc-300 dark:border-zinc-600 text-zinc-700 dark:text-zinc-300 rounded hover:bg-zinc-100 dark:hover:bg-zinc-700 transition-colors disabled:opacity-50'
const btnPrimary = 'px-4 py-2 text-sm bg-blue-600 text-white rounded hover:bg-blue-700 transition-colors disabled:opacity-40'
const btnDanger = 'px-4 py-2 text-sm border border-red-300 dark:border-red-800 text-red-600 dark:text-red-400 rounded hover:bg-red-50 dark:hover:bg-red-950/30 transition-colors disabled:opacity-50'

function SessionCard({ session, onResume, onDiscarded }: { session: SessionSummary; onResume: () => void; onDiscarded: (taskId: string) => void }) {
  const [discarding, setDiscarding] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const { selection } = session

  async function handleDiscard() {
    setDiscarding(true)
    setError(null)
    try {
      await api.discardSession(session.task_id)
      onDiscarded(session.task_id)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not discard this session.')
      setDiscarding(false)
    }
  }

  return (
    <div className="rounded-xl border-2 border-zinc-300 dark:border-zinc-700 p-5">
      <div className="mb-3">
        <strong className="text-zinc-900 dark:text-zinc-100">
          {TASK_TITLES[session.task] ?? session.task}: {isCamtrap(selection) ? selection.title : selection.collection.name}
        </strong>
        <p className="text-zinc-500 dark:text-zinc-400 text-xs mt-0.5">Started {formatDateTime(session.created_at)}</p>
      </div>
      <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm mb-4">
        {isCamtrap(selection) ? (
          <>
            <dt className="text-zinc-500 dark:text-zinc-400">Camtrap DP</dt>
            <dd className="text-zinc-800 dark:text-zinc-200 font-mono break-all">{selection.location}</dd>
            <dt className="text-zinc-500 dark:text-zinc-400">Deployments</dt>
            <dd className="text-zinc-800 dark:text-zinc-200">{selection.deployments.length}</dd>
          </>
        ) : (
          <>
            <dt className="text-zinc-500 dark:text-zinc-400">Research project</dt>
            <dd className="text-zinc-800 dark:text-zinc-200">{selection.research_project.name}</dd>
            <dt className="text-zinc-500 dark:text-zinc-400">Classification project</dt>
            <dd className="text-zinc-800 dark:text-zinc-200">{selection.classification_project.name}</dd>
            <dt className="text-zinc-500 dark:text-zinc-400">Deployments</dt>
            <dd className="text-zinc-800 dark:text-zinc-200">
              {selection.all_deployments ? `All (${selection.deployments.length})` : selection.deployments.length}
            </dd>
          </>
        )}
      </dl>

      {error && <p className="text-sm text-red-600 dark:text-red-400 mb-3">{error}</p>}

      <div className="flex items-center gap-2">
        <button type="button" className={btnPrimary} onClick={onResume} disabled={discarding}>Resume</button>
        <button type="button" className={btnDanger} onClick={handleDiscard} disabled={discarding}>
          {discarding ? 'Discarding…' : 'Discard'}
        </button>
      </div>
    </div>
  )
}

export default function ResumeSessionsPage({ sessions, onResume, onDiscarded, onSkip }: Props) {
  usePageTrail({ title: 'Unfinished runs', icon: TRAIL_ICONS.resume, description: 'Runs left before they finished' })
  return (
    <div className={PAGE_CLASS}>
      <PageTitle
        title={sessions.length > 1 ? 'Unfinished runs' : 'Unfinished run'}
        description={`${sessions.length === 1
          ? 'A previous run was left before it finished. Resume it to pick up where it left off.'
          : 'These runs were left before they finished. Resume one to pick up where it left off.'} Credentials are never saved in a session, so you may be asked for them again.`}
      />

      <div className="space-y-4 mb-6">
        {sessions.map((session) => (
          <SessionCard key={session.task_id} session={session} onResume={() => onResume(session)} onDiscarded={onDiscarded} />
        ))}
      </div>

      <button type="button" className={btnOutline} onClick={onSkip}>Start a new run instead</button>
    </div>
  )
}
