import { useEffect, useState } from 'react'
import { api } from '../api'
import type { CamtrapSelection, PackageSummary } from '../types'
import ErrorText from './ErrorText'

const inputClass = 'w-full rounded border border-zinc-300 dark:border-zinc-600 bg-white dark:bg-zinc-800 px-3 py-2 text-sm text-zinc-900 dark:text-zinc-100'
const btnPrimary = 'px-4 py-2 text-sm bg-blue-600 text-white rounded hover:bg-blue-700 transition-colors disabled:opacity-40 shrink-0'
const hintClass = 'text-xs text-zinc-500 dark:text-zinc-400 mt-1'

const SOURCES: { value: CamtrapSelection['source']; label: string; field: string; placeholder: string; hint: string }[] = [
  {
    value: 'folder', label: 'Local folder', field: 'Folder of the package', placeholder: '/home/me/datasets/my-package',
    hint: 'The folder with datapackage.json, on this computer. It is only read.',
  },
  {
    value: 'url', label: 'Remote address', field: 'Address of the package', placeholder: 'https://example.org/my-package.zip',
    hint: 'The address of a zip with the whole package. It is downloaded and kept on this computer.',
  },
]

interface Props {
  /** The selection while there is something to upload, null otherwise. */
  onSelectionChange: (selection: CamtrapSelection | null) => void
}

/** Picks a Camtrap DP package and which of its deployments are uploaded. */
export default function CamtrapSelectionForm({ onSelectionChange }: Props) {
  const [source, setSource] = useState<CamtrapSelection['source']>('folder')
  const [location, setLocation] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [summary, setSummary] = useState<PackageSummary | null>(null)
  const [excluded, setExcluded] = useState<Set<string>>(new Set())
  const [includePrivate, setIncludePrivate] = useState(false)
  const kind = SOURCES.find((s) => s.value === source)!

  const chosen = summary?.deployments.filter((d) => !excluded.has(d.deployment_id)) ?? []
  const images = chosen.reduce((sum, d) => sum + d.images, 0)
  const notPublic = chosen.reduce((sum, d) => sum + d.private, 0)
  const missing = chosen.reduce((sum, d) => sum + d.missing, 0)
  const nothingPublic = !includePrivate && images > 0 && notPublic === images

  useEffect(() => {
    const deployments = summary?.deployments.map((d) => d.deployment_id).filter((id) => !excluded.has(id)) ?? []
    onSelectionChange(summary && deployments.length && !nothingPublic
      ? { source: summary.source, location: summary.location, title: summary.title, deployments, include_private: includePrivate }
      : null)
  }, [summary, excluded, includePrivate, nothingPublic, onSelectionChange])

  /** What was loaded is no longer what the fields say. */
  function forget() {
    setSummary(null)
    setError(null)
    setExcluded(new Set())
    setIncludePrivate(false)
  }

  async function load() {
    forget()
    setLoading(true)
    try {
      setSummary(await api.camtrapInspect(source, location.trim()))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not load the package.')
    } finally {
      setLoading(false)
    }
  }

  function toggle(id: string) {
    setExcluded((current) => {
      const next = new Set(current)
      if (!next.delete(id)) next.add(id)
      return next
    })
  }

  return (
    <div>
      <fieldset className="flex gap-5 mb-4 text-sm" disabled={loading}>
        <legend className="sr-only">Where the package is</legend>
        {SOURCES.map((s) => (
          <label key={s.value} className="flex items-center gap-2 cursor-pointer">
            <input type="radio" name="camtrap-source" checked={source === s.value} onChange={() => { setSource(s.value); setLocation(''); forget() }} />
            {s.label}
          </label>
        ))}
      </fieldset>
      <form onSubmit={(e) => { e.preventDefault(); if (location.trim() && !loading) load() }}>
        <label className="block text-sm font-medium mb-1" htmlFor="camtrap-location">{kind.field}</label>
        <div className="flex gap-2">
          <input
            id="camtrap-location" className={inputClass} placeholder={kind.placeholder} value={location} disabled={loading}
            onChange={(e) => { setLocation(e.target.value); forget() }}
          />
          <button type="submit" className={btnPrimary} disabled={!location.trim() || loading}>
            {loading ? 'Loading…' : 'Load package'}
          </button>
        </div>
        <p className={hintClass}>{kind.hint}</p>
      </form>
      {error && <ErrorText message={error} className="mt-3" />}

      {summary && (
        <div className="mt-6">
          <strong className="text-zinc-900 dark:text-zinc-100">{summary.title}</strong>
          <p className={hintClass}>
            Valid Camtrap DP · {summary.media_license ? `media licence: ${summary.media_license}` : 'no media licence declared'}
            {summary.other_media > 0 && ` · ${summary.other_media.toLocaleString()} media that are not images are left out`}
          </p>
          <ul className="mt-3 max-h-60 overflow-auto divide-y divide-zinc-200 dark:divide-zinc-700 text-sm">
            {summary.deployments.map((d) => (
              <li key={d.deployment_id}>
                <label className="flex items-center gap-3 py-1.5 cursor-pointer">
                  <input type="checkbox" checked={!excluded.has(d.deployment_id)} onChange={() => toggle(d.deployment_id)} />
                  <span className="font-mono flex-1 break-all">{d.deployment_id}</span>
                  <span className="text-zinc-500 dark:text-zinc-400 text-xs">{d.images.toLocaleString()} images</span>
                </label>
              </li>
            ))}
          </ul>
          {notPublic > 0 && (
            <div className="mt-4 p-3 rounded border border-amber-300 dark:border-amber-800 text-sm">
              <p className="mb-2">
                {notPublic.toLocaleString()} of the {images.toLocaleString()} images are marked as not public by the package.
                {!includePrivate && ' They are not uploaded.'}
              </p>
              <label className="flex items-center gap-2 cursor-pointer">
                <input type="checkbox" checked={includePrivate} onChange={(e) => setIncludePrivate(e.target.checked)} />
                Upload the images marked as not public too
              </label>
              <p className={hintClass}>Volunteers see what is uploaded: check that none of them shows people or places that must stay private.</p>
            </div>
          )}
          {missing > 0 && (
            <p className="mt-3 text-sm text-amber-700 dark:text-amber-400">
              The files of {missing.toLocaleString()} images are not in the package: they will fail to upload.
            </p>
          )}
        </div>
      )}
    </div>
  )
}
