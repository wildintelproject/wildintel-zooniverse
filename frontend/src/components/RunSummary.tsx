// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { useState } from 'react'
import type { ReactNode } from 'react'
import { isCamtrap } from '../types'
import { LineIcon } from './TaskCard'
import { TRAIL_ICONS } from './Trail'
import type { CamtrapSelection, Selection, UploadCriteria, ZooniverseDestination } from '../types'

export interface Row { label: string; value: ReactNode; code?: boolean }


const images = (n: number) => `${n.toLocaleString()} images`

function packageRows(s: CamtrapSelection): Row[] {
  return [
    { label: 'Camtrap DP', value: s.title },
    { label: s.source === 'folder' ? 'Folder' : 'Address', value: s.location, code: true },
    { label: 'Not public images', value: s.include_private ? 'Uploaded too' : 'Left out' },
    { label: 'Deployments', value: `${s.deployments.length} selected` },
  ]
}

function trapperRows(s: Exclude<Selection, CamtrapSelection>): Row[] {
  const total = s.deployments.every((d) => d.image_count != null) ? s.deployments.reduce((sum, d) => sum + (d.image_count ?? 0), 0) : null
  return [
    { label: 'Trapper', value: s.url, code: true },
    { label: 'Research project', value: s.research_project.name },
    { label: 'Classification project', value: s.classification_project.name },
    { label: 'Collection', value: s.collection.name },
    { label: 'Deployments', value: `${s.all_deployments ? 'All ' : ''}${s.deployments.length}${s.all_deployments ? '' : ' selected'}${total === null ? '' : ` · ${images(total)}`}` },
  ]
}

/** The rows that say which images were chosen. */
export const selectionRows = (s: Selection): Row[] => (isCamtrap(s) ? packageRows(s) : trapperRows(s))

/** The rows of the images chosen, for the Filters step. */
export function SelectionCard({ selection }: { selection: Selection }) {
  return <PlanTable rows={isCamtrap(selection) ? packageRows(selection) : trapperRows(selection)} label="Images chosen" />
}

function criteriaRows(criteria: UploadCriteria): Row[] {
  const removed = [criteria.remove_middle_humans && 'humans', criteria.remove_middle_vehicles && 'vehicles'].filter(Boolean)
  return [
    { label: 'Sequences', value: `Gap over ${criteria.max_interval} s starts a new one · ${criteria.images_per_sequence} images each` },
    { label: 'Images', value: criteria.only_classified ? 'Classified only' : 'Classified or not' },
    { label: 'Middle sequences', value: removed.length ? `Without ${removed.join(' or ')}` : 'Nothing removed' },
    { label: 'Empty sequences', value: criteria.collapse_empty_sequences ? 'Collapsed to their second image' : 'Kept whole' },
  ]
}

const BOOK = <svg aria-hidden="true" viewBox="0 0 24 24" className="h-5 w-5 fill-none stroke-emerald-600 dark:stroke-emerald-400" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" /><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" /></svg>

function PlanTable({ rows, label }: { rows: Row[]; label: string }) {
  return (
    <table aria-label={label} className="w-full text-sm">
      <tbody>
        {rows.map((r) => (
          <tr key={r.label} className="border-b border-zinc-200 dark:border-zinc-700 last:border-b-0">
            <th scope="row" className="w-1/3 py-2 pr-4 text-left align-top font-medium text-zinc-500 dark:text-zinc-400">{r.label}</th>
            <td className={`min-w-0 break-words py-2 text-zinc-900 dark:text-zinc-100 ${r.code ? 'font-mono text-xs' : ''}`}>{r.value}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

/** What is going to be done, as one card with its rows — the review before a run starts. */
export function PlanCard({ rows, note }: { rows: Row[]; note?: ReactNode }) {
  return (
    <div className="mb-4 space-y-4">
      <section aria-label="What is going to be done" className="rounded-2xl border border-zinc-200 dark:border-zinc-700 bg-zinc-50/60 dark:bg-zinc-800/30 p-5">
        <h6 className="mb-4 flex items-center gap-2 border-b border-zinc-200 dark:border-zinc-700 pb-3 text-sm font-bold uppercase tracking-wide text-zinc-800 dark:text-zinc-100">{BOOK}What is going to be done</h6>
        <PlanTable rows={rows} label="Plan" />
        {note && <p className="mt-3 text-xs text-zinc-500 dark:text-zinc-400">{note}</p>}
      </section>
    </div>
  )
}

/** A group of the plan: its icon and its name — closed at first, into a line that says it — and, open, its rows. */
function PlanGroup({ title, icon, rows, summary }: { title: string; icon: ReactNode; rows: Row[]; summary: ReactNode }) {
  const [open, setOpen] = useState(false)
  return (
    <div className="border-b border-zinc-200 dark:border-zinc-700 py-3 first:pt-0 last:border-b-0 last:pb-0">
      <button type="button" aria-expanded={open} onClick={() => setOpen((o) => !o)} className="flex w-full items-center gap-3 text-left">
        <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-blue-100 text-blue-700 dark:bg-blue-950 dark:text-blue-300"><LineIcon size={18}>{icon}</LineIcon></span>
        <span className="min-w-0 flex-1">
          <span className="block text-base font-semibold text-zinc-900 dark:text-zinc-100">{title}</span>
          {!open && <span className="block truncate text-sm text-zinc-500 dark:text-zinc-400">{summary}</span>}
        </span>
        <span aria-hidden="true" className="shrink-0 text-zinc-500 dark:text-zinc-400"><LineIcon size={16}>{open ? <path d="M6 15l6-6 6 6" /> : <path d="M6 9l6 6 6-6" />}</LineIcon></span>
      </button>
      {open && <div className="mt-2 pl-12"><PlanTable rows={rows} label={title} /></div>}
    </div>
  )
}

/** What the upload is going to do, as the review of wildintel-uploader says it: one card, in groups — the images, the
 * criteria of the sequences and the destination — each with its icon. */
export function RunPlan({ selection, criteria, destination }: { selection: Selection; criteria: UploadCriteria | null; destination: ZooniverseDestination | null }) {
  const camtrap = isCamtrap(selection)
  return (
    <div className="mb-4 space-y-4">
      <section aria-label="What is going to be done" className="rounded-2xl border border-zinc-200 dark:border-zinc-700 bg-zinc-50/60 dark:bg-zinc-800/30 p-5">
        <h6 className="mb-4 flex items-center gap-2 border-b border-zinc-200 dark:border-zinc-700 pb-3 text-sm font-bold uppercase tracking-wide text-zinc-800 dark:text-zinc-100">{BOOK}What is going to be done</h6>
        <PlanGroup title={camtrap ? 'Camtrap DP package' : 'Trapper'} icon={camtrap ? TRAIL_ICONS.camtrapdp : TRAIL_ICONS.trapper} rows={selectionRows(selection)}
          summary={camtrap ? `${selection.title} · ${selection.deployments.length} deployment(s)` : `${selection.collection.name} · ${selection.all_deployments ? 'all ' : ''}${selection.deployments.length} deployment(s)`} />
        {criteria && <PlanGroup title="Sequences" icon={TRAIL_ICONS.sequences} rows={criteriaRows(criteria)}
          summary={`A gap over ${criteria.max_interval} s starts a new sequence · ${criteria.images_per_sequence >= 100000 ? 'all images' : `${criteria.images_per_sequence} images each`}`} />}
        {destination && (
          <PlanGroup title="Zooniverse" icon={TRAIL_ICONS.upload} summary={`${destination.project.name} → ${destination.subject_set_name}`} rows={[
            { label: 'Zooniverse project', value: <>{destination.project.name} <span className="font-mono text-xs text-zinc-500 dark:text-zinc-400">{destination.project.slug}</span></> },
            { label: 'Subject set', value: destination.subject_set_name, code: true },
          ]} />
        )}
        <p className="mt-4 text-xs text-zinc-500 dark:text-zinc-400">The images are sent to the new subject set. All of this is saved in this session — you can close the app and resume it later.</p>
      </section>
    </div>
  )
}

const CHIP = 'inline-flex min-w-0 items-center gap-1.5 rounded-lg border border-zinc-200 dark:border-zinc-700 bg-zinc-100 dark:bg-zinc-800/70 px-3 py-1.5 text-sm text-zinc-500 dark:text-zinc-400'
const STRONG = 'truncate font-mono font-semibold text-zinc-900 dark:text-zinc-100'

function Chip({ label, children }: { label?: string; children: ReactNode }) {
  return <span className={CHIP}>{label && <span className="shrink-0">{label}:</span>}<strong className={STRONG}>{children}</strong></span>
}

const totalImages = (s: Selection) => {
  if (isCamtrap(s)) return null
  return s.deployments.every((d) => d.image_count != null) ? s.deployments.reduce((sum, d) => sum + (d.image_count ?? 0), 0) : null
}

/** What was chosen in the steps before, as chips under the progress bar, with the details one press away. */
export function ChoicesBar({ selection, criteria }: { selection: Selection; criteria?: UploadCriteria | null }) {
  const [open, setOpen] = useState(false)
  const n = totalImages(selection)
  const scope = isCamtrap(selection)
    ? `${selection.deployments.length} deployment${selection.deployments.length === 1 ? '' : 's'}`
    : `${selection.all_deployments ? `All ${selection.deployments.length}` : `${selection.deployments.length} selected`}${n === null ? '' : ` · ${images(n)}`}`
  return (
    <section aria-label="What you chose" className="mb-8 -mt-4 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900/60 px-5 py-3">
      {/* Only the last choices, on one line: the rest is in the details. */}
      <div className="flex items-center gap-2">
        <div className="flex min-w-0 flex-1 items-center gap-2">
          {isCamtrap(selection)
            ? <Chip label={selection.source === 'folder' ? 'Folder' : 'Address'}>{selection.location}</Chip>
            : <Chip label="Collection">{selection.collection.name}</Chip>}
          <Chip label="Scope">{scope}</Chip>
          {criteria && <Chip label="Sequences">{criteria.max_interval} s · {criteria.images_per_sequence >= 100000 ? 'all images' : `${criteria.images_per_sequence} per sequence`}</Chip>}
        </div>
        <button type="button" aria-expanded={open} onClick={() => setOpen((o) => !o)} className="shrink-0 px-2 text-sm font-semibold text-zinc-500 dark:text-zinc-400 hover:text-zinc-900 dark:hover:text-zinc-100">
          Details {open ? '▴' : '▾'}
        </button>
      </div>
      {open && (
        <div className="mt-2">
          <SelectionCard selection={selection} />
          <p className="mt-2 break-words font-mono text-xs text-zinc-500 dark:text-zinc-400">
            {isCamtrap(selection) ? selection.deployments.join(', ') : selection.deployments.map((d) => d.deployment_id).join(', ')}
          </p>
        </div>
      )}
    </section>
  )
}
