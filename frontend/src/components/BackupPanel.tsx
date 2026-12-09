// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { useState } from 'react'
import { api } from '../api'
import type { BackupContents, BackupKind, Restoration } from '../types'

const btnOutline = 'px-4 py-2 text-sm border border-zinc-300 dark:border-zinc-600 text-zinc-700 dark:text-zinc-300 rounded hover:bg-zinc-100 dark:hover:bg-zinc-700 transition-colors disabled:opacity-50'
const btnPrimary = 'px-4 py-2 text-sm bg-blue-600 text-white rounded hover:bg-blue-700 transition-colors disabled:opacity-40'
const hintClass = 'text-sm text-zinc-500 dark:text-zinc-400'

const KIND_NAMES: Record<BackupKind, string> = { configs: 'Configs', reports: 'Reports' }
const KINDS = Object.keys(KIND_NAMES) as BackupKind[]

function message(e: unknown, otherwise: string): string {
  return e instanceof Error ? e.message : otherwise
}

/** Makes a backup of the settings and the reports, and restores one. */
export default function BackupPanel({ onRestored }: { onRestored: () => void }) {
  const [withReports, setWithReports] = useState(false)
  const [file, setFile] = useState<File | null>(null)
  const [contents, setContents] = useState<BackupContents | null>(null)
  const [replace, setReplace] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [done, setDone] = useState<Restoration | null>(null)

  async function choose(chosen: File | null) {
    setFile(chosen)
    setContents(null)
    setDone(null)
    setError(null)
    setReplace(false)
    if (!chosen) return
    setBusy(true)
    try {
      setContents(await api.readBackup(chosen))
    } catch (e) {
      setError(message(e, 'The file could not be read.'))
    } finally {
      setBusy(false)
    }
  }

  async function restore() {
    if (!file) return
    if (replace && !window.confirm('Replace what is already here with what the backup holds?')) return
    setBusy(true)
    setError(null)
    try {
      setDone(await api.restoreBackup(file, replace))
      setContents(null)
      onRestored()
    } catch (e) {
      setError(message(e, 'It could not be restored.'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-8">
      <section>
        <h5 className="text-base font-semibold mb-1">Make a backup</h5>
        <p className={`${hintClass} mb-3`}>
          A .zip with your configs. Passwords, images and unfinished sessions are never in it.
        </p>
        <label className="flex items-center gap-2 text-sm mb-3">
          <input type="checkbox" checked={withReports} onChange={(e) => setWithReports(e.target.checked)} />
          Include the reports (they name folders and files of this computer)
        </label>
        <a className={`${btnPrimary} inline-block`} href={api.backupUrl(withReports)} download>Download backup</a>
      </section>

      <section>
        <h5 className="text-base font-semibold mb-1">Restore a backup</h5>
        <p className={`${hintClass} mb-3`}>
          Choose the file to see what it holds. Your passwords and folders are kept.
        </p>
        <input type="file" accept=".zip,application/zip" aria-label="Backup file" disabled={busy}
               onChange={(e) => void choose(e.target.files?.[0] ?? null)} className="text-sm" />
        {error && <p role="alert" className="mt-3 text-sm text-red-600 dark:text-red-400">{error}</p>}

        {contents && (
          <div className="mt-4 space-y-3">
            <p className="text-sm">
              Made {contents.manifest.created_at ? `on ${new Date(contents.manifest.created_at).toLocaleString()}` : ''}
              {contents.manifest.app_version ? ` with version ${contents.manifest.app_version}` : ''}.
            </p>
            <ul className="m-0 list-none p-0 text-sm">
              {KINDS.map((kind) => {
                const items = contents.items.filter((i) => i.kind === kind)
                if (items.length === 0) return null
                const here = items.filter((i) => i.here).length
                return (
                  <li key={kind}>
                    <strong>{KIND_NAMES[kind]}</strong>: {items.length}, {here} already here
                    {kind !== 'reports' && <span className={hintClass}> — {items.map((i) => i.name).join(', ')}</span>}
                  </li>
                )
              })}
            </ul>
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={replace} onChange={(e) => setReplace(e.target.checked)} />
              Replace what is already here too
            </label>
            <button type="button" className={btnOutline} disabled={busy} onClick={() => void restore()}>
              {busy ? 'Restoring…' : 'Restore'}
            </button>
          </div>
        )}

        {done && (
          <div className="mt-4 space-y-3">
            <div role="status" className="text-sm text-emerald-700 dark:text-emerald-400">
              <p>Restored.</p>
              {KINDS.filter((kind) => Object.values(done.summary[kind] ?? {}).some(Boolean)).map((kind) => (
                <p key={kind}>
                  {KIND_NAMES[kind]}: {done.summary[kind].added} added, {done.summary[kind].replaced} replaced, {done.summary[kind].kept} left as they were.
                </p>
              ))}
            </div>
          </div>
        )}
      </section>
    </div>
  )
}
