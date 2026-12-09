import { useState } from 'react'
import { useExpert } from '../lib/preferences'
import ErrorText from './ErrorText'

/** One deployment to choose from, whatever the source: Trapper's, or a Camtrap DP package's. */
export interface PickableDeployment {
  /** What identifies it among the others. */
  key: string
  /** What is shown, and searched. */
  id: string
  /** How many images it has. */
  images: number
  /** Also searched. */
  location?: string | null
  /** Said on the right of each one, when there is something to say. */
  note?: string
}

const inputClass = 'w-full px-3 py-2 text-sm rounded border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-800 text-zinc-900 dark:text-zinc-100 focus:outline-none focus:ring-1 focus:ring-blue-500 font-mono'

interface Props {
  items: PickableDeployment[]
  /** The keys chosen. */
  chosen: ReadonlySet<string>
  onChange: (chosen: Set<string>) => void
  loading?: boolean
  error?: string | null
  /** Said when there is none to choose from. */
  emptyMessage: string
}

/** The choice of deployments, the same for every source — in expert mode; in normal all are used: how many are selected with how many images, and a list to
 * change that — filtered by id or location, all at once or one by one. */
export default function DeploymentPicker({ items, chosen, onChange, loading = false, error = null, emptyMessage }: Props) {
  const expert = useExpert()
  const [filter, setFilter] = useState('')
  // The list, folded away behind the summary.
  const [listOpen, setListOpen] = useState(false)

  const allChosen = items.length > 0 && chosen.size === items.length
  const chosenImages = items.filter((d) => chosen.has(d.key)).reduce((sum, d) => sum + d.images, 0)
  const needle = filter.trim().toLowerCase()
  const shown = needle ? items.filter((d) => [d.id, d.location ?? ''].some((v) => v.toLowerCase().includes(needle))) : items

  function toggle(key: string) {
    const next = new Set(chosen)
    if (!next.delete(key)) next.add(key)
    onChange(next)
  }

  // Normal mode: every deployment is used, there is nothing to choose — unless there is something to say.
  if (!expert && items.length > 0) return null

  return (
    <>
      <div className="flex items-center justify-between mb-4">
        <h4 className="text-base font-semibold text-zinc-700 dark:text-zinc-300">Deployments</h4>
        {chosen.size > 0 && (
          <svg role="img" aria-label="Done" className="w-5 h-5 text-emerald-600 dark:text-emerald-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.75}>
            <circle cx="12" cy="12" r="9" />
            <path strokeLinecap="round" strokeLinejoin="round" d="M8 12.5l2.7 2.7L16 9.5" />
          </svg>
        )}
      </div>
      {loading && (
        <p className="text-sm text-zinc-500 dark:text-zinc-400 flex items-center gap-2">
          <span className="w-4 h-4 border border-zinc-400 border-t-transparent rounded-full animate-spin" /> Loading deployments…
        </p>
      )}
      {error && <ErrorText message={error} />}
      {!loading && !error && items.length === 0 && <p className="text-sm text-zinc-500 dark:text-zinc-400">{emptyMessage}</p>}
      {items.length > 0 && (
        <div>
          <div className={`flex items-center justify-between gap-3 flex-wrap p-4 rounded-lg border border-zinc-200 dark:border-zinc-700 ${listOpen ? 'rounded-b-none' : ''}`}>
            <div>
              <p className="text-lg font-semibold text-zinc-900 dark:text-zinc-100">
                {chosen.size.toLocaleString()} of {items.length.toLocaleString()} deployments selected
              </p>
              <p className="text-xs text-zinc-500 dark:text-zinc-400">{chosenImages.toLocaleString()} images included</p>
            </div>
            <button
              type="button" aria-expanded={listOpen} onClick={() => setListOpen((v) => !v)}
              className="px-4 py-2 text-sm border border-zinc-300 dark:border-zinc-600 text-zinc-700 dark:text-zinc-300 rounded hover:bg-zinc-100 dark:hover:bg-zinc-700 transition-colors"
            >
              {listOpen ? 'Hide list' : 'Change selection'}
            </button>
          </div>
          {listOpen && (
            <div className="border border-t-0 border-zinc-200 dark:border-zinc-700 rounded-b-lg p-3">
              <div className="relative mb-3">
                <svg aria-hidden="true" className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-zinc-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.75}>
                  <circle cx="11" cy="11" r="6.5" />
                  <path strokeLinecap="round" d="M16 16l4 4" />
                </svg>
                <input
                  aria-label="Filter deployments" className={`${inputClass} pl-9`} placeholder="Filter by id or location"
                  value={filter} onChange={(e) => setFilter(e.target.value)}
                />
              </div>
              <label className="flex items-center gap-3 px-3 py-2 text-sm font-semibold text-zinc-700 dark:text-zinc-300 cursor-pointer border-b border-zinc-200 dark:border-zinc-700">
                <input type="checkbox" checked={allChosen} onChange={() => onChange(allChosen ? new Set() : new Set(items.map((d) => d.key)))} />
                Select all {items.length.toLocaleString()}
              </label>
              <ul className="divide-y divide-zinc-200 dark:divide-zinc-700 max-h-72 overflow-y-auto">
                {shown.map((d) => (
                  <li key={d.key}>
                    <label className="flex items-center gap-3 px-3 py-2 text-sm cursor-pointer hover:bg-zinc-50 dark:hover:bg-zinc-800/50">
                      <input type="checkbox" checked={chosen.has(d.key)} onChange={() => toggle(d.key)} aria-label={d.id} />
                      <span className="font-mono text-zinc-900 dark:text-zinc-100">{d.id}</span>
                      <span className="ml-auto text-xs text-zinc-500 dark:text-zinc-400 whitespace-nowrap">{d.images.toLocaleString()} images</span>
                      {d.note && <span className="text-xs text-zinc-500 dark:text-zinc-400 whitespace-nowrap w-40 text-right">{d.note}</span>}
                    </label>
                  </li>
                ))}
              </ul>
            </div>
          )}
          {chosen.size === 0 && <p className="text-sm text-red-600 dark:text-red-400 mt-2">Choose at least one deployment.</p>}
        </div>
      )}
    </>
  )
}
