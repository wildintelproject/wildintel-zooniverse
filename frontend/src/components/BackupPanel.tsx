// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { api } from '../api'
import type { BackupContents, BackupKind, Restoration } from '../types'
import ChoiceCards from './ChoiceCards'

const btnOutline = 'px-4 py-2 text-sm border border-zinc-300 dark:border-zinc-600 text-zinc-700 dark:text-zinc-300 rounded hover:bg-zinc-100 dark:hover:bg-zinc-700 transition-colors disabled:opacity-50'
const btnPrimary = 'px-4 py-2 text-sm bg-blue-600 text-white rounded hover:bg-blue-700 transition-colors disabled:opacity-40'
const hintClass = 'text-sm text-zinc-500 dark:text-zinc-400'

const KIND_NAMES: Record<BackupKind, string> = { configs: 'Configs', reports: 'Reports' }
const KINDS = Object.keys(KIND_NAMES) as BackupKind[]

function message(e: unknown, otherwise: string): string {
  return e instanceof Error ? e.message : otherwise
}

type Mode = 'backup' | 'restore'

/** The switch of an option — the same as wildintel-uploader's. */
function Option({ label, hint, checked, onChange, disabled = false }: { label: string; hint: ReactNode; checked: boolean; onChange: (v: boolean) => void; disabled?: boolean }) {
  return (
    <div className="flex items-center justify-between gap-6 rounded-xl border border-zinc-200 dark:border-zinc-700 px-4 py-3">
      <div className="min-w-0">
        <p className="text-sm font-semibold text-zinc-900 dark:text-zinc-100">{label}</p>
        <p className={`${hintClass} mt-0.5`}>{hint}</p>
      </div>
      <button type="button" role="switch" aria-checked={checked} aria-label={label} disabled={disabled} onClick={() => onChange(!checked)}
              className={`relative h-6 w-11 shrink-0 rounded-full transition-colors disabled:opacity-50 ${checked ? 'bg-blue-600' : 'bg-zinc-300 dark:bg-zinc-600'}`}>
        <span className={`absolute left-0.5 top-0.5 h-5 w-5 rounded-full bg-white transition-transform ${checked ? 'translate-x-5' : ''}`} />
      </button>
    </div>
  )
}

const DONE_BOX = 'rounded-xl border border-emerald-300 dark:border-emerald-800 bg-emerald-50 dark:bg-emerald-950/40 p-4 text-sm text-emerald-900 dark:text-emerald-200'

/** Makes a backup of the settings and the reports, and restores one: first the choice between the two, as cards. */
export default function BackupPanel({ onRestored }: { onRestored: () => void }) {
  const [mode, setMode] = useState<Mode | null>(null)
  const picker = useRef<HTMLInputElement>(null)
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

  function choose_mode(next: Mode) {
    setMode(next)
    setFile(null); setContents(null); setDone(null); setError(null); setReplace(false)
  }

  return (
    <div className="space-y-6">
      <p className={hintClass}>Keep your configs in a file, and put them back from there.</p>
      <ChoiceCards<Mode> label="What do you want to do?" value={mode} onChange={choose_mode}
        choices={[
          { value: 'backup', label: 'Make a backup', description: 'Keep your configs in a .zip file', icon: <><path d="M12 3v12M8 11l4 4 4-4" /><path d="M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2" /></> },
          { value: 'restore', label: 'Restore a backup', description: 'Put back what a backup file holds', icon: <><path d="M12 21V9M8 13l4-4 4 4" /><path d="M4 7V5a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v2" /></> },
        ]} />

      {mode === 'backup' && (
        <section className="space-y-4" aria-label="Make a backup">
          <Option label="Include the reports" checked={withReports} onChange={setWithReports}
                  hint="Off: only the configs. The reports name folders and files of this computer." />
          <section className="rounded-xl border border-zinc-200 dark:border-zinc-700 p-4">
            <h6 className="mb-3 border-b border-zinc-200 dark:border-zinc-700 pb-3 text-sm font-bold uppercase tracking-wide text-zinc-800 dark:text-zinc-100">It will hold</h6>
            <ul className="space-y-1.5 text-sm text-zinc-800 dark:text-zinc-200">
              <li>Your configs <span className={hintClass}>(without the passwords)</span></li>
              {withReports && <li>The reports</li>}
            </ul>
            <p className={`${hintClass} mt-3`}>Images and unfinished runs are never in it.</p>
          </section>
          <a className={`${btnPrimary} inline-flex items-center gap-2`} href={api.backupUrl(withReports)} download>
            <svg aria-hidden="true" viewBox="0 0 24 24" className="h-4 w-4 fill-none stroke-current" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M12 4v12M7 11l5 5 5-5M4 20h16" /></svg>
            Download backup
          </a>
        </section>
      )}

      {mode === 'restore' && (
        <section className="space-y-4" aria-label="Restore a backup">
          <div className="flex flex-wrap items-center gap-3">
            <button type="button" className={btnOutline} disabled={busy} onClick={() => picker.current?.click()}>Choose the backup…</button>
            {file && <span className="font-mono text-sm break-all text-zinc-600 dark:text-zinc-300">{file.name}</span>}
            <input ref={picker} type="file" accept=".zip,application/zip" aria-label="Backup file" disabled={busy} className="sr-only"
                   onChange={(e) => void choose(e.target.files?.[0] ?? null)} />
          </div>
          {error && <p role="alert" className="text-sm text-red-600 dark:text-red-400">{error}</p>}

          {contents && (
            <div className="space-y-4">
              <div className="rounded-xl border border-zinc-200 dark:border-zinc-700 p-4">
                <p className="text-sm font-semibold">
                  Made {contents.manifest.created_at ? `on ${new Date(contents.manifest.created_at).toLocaleString()}` : ''}
                  {contents.manifest.app_version ? `, by version ${contents.manifest.app_version}` : ''}
                </p>
                <p className={`${hintClass} mb-2 mt-0.5`}>It holds:</p>
                <ul className="list-disc space-y-0.5 pl-5 text-sm">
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
              </div>
              <Option label="Replace what is already here too" checked={replace} onChange={setReplace}
                      hint={replace ? 'What the backup holds wins over what is already here.' : 'Off: what is already here is left as it is; only what is missing is added. Your passwords and folders are kept either way.'} />
              <button type="button" className={btnPrimary} disabled={busy} onClick={() => void restore()}>
                {busy ? 'Restoring…' : 'Restore'}
              </button>
            </div>
          )}

          {done && (
            <div role="status" className={DONE_BOX}>
              <p className="font-semibold">Restored</p>
              <ul className="mt-1 list-disc space-y-0.5 pl-5">
                {KINDS.filter((kind) => Object.values(done.summary[kind] ?? {}).some(Boolean)).map((kind) => (
                  <li key={kind}>
                    {KIND_NAMES[kind]}: {done.summary[kind].added} added, {done.summary[kind].replaced} replaced, {done.summary[kind].kept} left as they were.
                  </li>
                ))}
              </ul>
            </div>
          )}
        </section>
      )}
    </div>
  )
}
