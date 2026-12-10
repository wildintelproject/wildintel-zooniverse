// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import SectionHead from './SectionHead'
import { useExpert } from '../lib/preferences'
import ErrorText from './ErrorText'
import PickTable, { LabelFrame, PickedTick, type PickColumn } from './PickTable'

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

interface Props {
  /** The number it has among the parts of the form, and the collection its images are in. */
  n?: number
  collectionName?: string
  items: PickableDeployment[]
  /** The keys chosen. */
  chosen: ReadonlySet<string>
  onChange: (chosen: Set<string>) => void
  loading?: boolean
  error?: string | null
  /** Said when there is none to choose from. */
  emptyMessage: string
}

const COLUMNS: PickColumn<PickableDeployment>[] = [
  { label: 'Deployment', className: 'px-4 py-3 font-mono font-semibold text-zinc-900 dark:text-zinc-100', cell: (d) => d.id, sort: (d) => d.id },
  { label: 'Location', className: 'px-4 py-3 font-mono text-xs text-zinc-600 dark:text-zinc-300', cell: (d) => d.location ?? '—', sort: (d) => d.location ?? '' },
  { label: 'Images', className: 'px-4 py-3 font-mono', cell: (d) => d.images.toLocaleString(), sort: (d) => d.images },
]
const COLUMNS_WITH_NOTE: PickColumn<PickableDeployment>[] = [
  ...COLUMNS, { label: 'Note', className: 'px-4 py-3 text-xs text-zinc-500 dark:text-zinc-400', cell: (d) => d.note ?? '' },
]

/** The choice of deployments, the same for every source — in expert mode; in normal all are used: a table to pick them from, searched by id or location and
 * sorted, with a bar that picks all at once and tells how many images they come to. */
export default function DeploymentPicker({ n = 1, collectionName, items, chosen, onChange, loading = false, error = null, emptyMessage }: Props) {
  const expert = useExpert()
  // Normal mode: every deployment is used, there is nothing to choose — unless there is something to say.
  if (!expert && items.length > 0) return null

  return (
    <>
      <SectionHead
        n={n} title="Deployments" done={chosen.size > 0}
        description={collectionName ? <>The deployments of <strong className="font-mono text-zinc-700 dark:text-zinc-200">{collectionName}</strong> whose images are used; all are chosen to begin with.</> : 'The deployments whose images are used; all are chosen to begin with.'}
      />
      <div className={n === undefined ? undefined : 'pl-11'}>
      {loading && (
        <p className="text-sm text-zinc-500 dark:text-zinc-400 flex items-center gap-2">
          <span className="w-4 h-4 border border-zinc-400 border-t-transparent rounded-full animate-spin" /> Loading deployments…
        </p>
      )}
      {error && <ErrorText message={error} />}
      {!loading && !error && items.length === 0 && <p className="text-sm text-zinc-500 dark:text-zinc-400">{emptyMessage}</p>}
      {items.length > 0 && (
        <div>
          <PickTable
            items={items} keyOf={(d) => d.key} defaultSort="Deployment"
            many={{ selected: chosen as Set<string>, onChange, noun: 'deployments selected', detail: (picked) => `${picked.reduce((sum, d) => sum + d.images, 0).toLocaleString()} images` }}
            columns={items.some((d) => d.note) ? COLUMNS_WITH_NOTE : COLUMNS}
            searchText={(d) => `${d.id} ${d.location ?? ''}`} searchPlaceholder="Search by id or location…" empty="No deployment matches."
            names={{ table: 'Deployments', search: 'Filter deployments', items: 'deployments', pick: (d) => d.id, pickPlaceholder: 'Select a deployment…' }}
            optionLabel={(d) => `${d.id}${d.location ? ` · ${d.location}` : ''} · ${d.images.toLocaleString()} images`}
            renderLabel={(d, picked, press) => (
              <LabelFrame picked={picked} name={d.id} onPress={press}>
                <span className="flex items-start justify-between gap-3">
                  <span>
                    <span className="block font-mono font-semibold text-zinc-900 dark:text-zinc-100">{d.id}</span>
                    <span className="block text-xs text-zinc-500 dark:text-zinc-400">{d.location ?? 'No location'} · {d.images.toLocaleString()} images{d.note ? ` · ${d.note}` : ''}</span>
                  </span>
                  {picked && <PickedTick />}
                </span>
              </LabelFrame>
            )}
          />
          {chosen.size === 0 && <p className="text-sm text-red-600 dark:text-red-400 mt-2">Choose at least one deployment.</p>}
        </div>
      )}
      </div>
    </>
  )
}
