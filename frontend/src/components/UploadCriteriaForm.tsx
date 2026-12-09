// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import SectionHead from './SectionHead'
import { Fragment, useEffect, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { useExpert } from '../lib/preferences'
import { api } from '../api'
import SequencesTable, { sequencesCsv } from './SequencesTable'
import { isCamtrap } from '../types'
import type { DeploymentCounts, PreviewCounts, Selection, UploadCriteria } from '../types'

const btnPrimary = 'px-4 py-2 text-sm rounded bg-blue-600 text-white hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center gap-2'
const hintClass = 'text-xs text-zinc-500 dark:text-zinc-400 mt-1'
const btnOutline = 'px-4 py-2 text-sm border border-zinc-300 dark:border-zinc-600 text-zinc-700 dark:text-zinc-300 rounded hover:bg-zinc-100 dark:hover:bg-zinc-700 transition-colors disabled:opacity-50 flex items-center gap-2'

function SmallSpinner() {
  return <div className="w-4 h-4 border border-zinc-500 border-t-zinc-200 rounded-full animate-spin" />
}

const CARD = 'rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900/60'
const PILL = 'shrink-0 rounded-full border px-2.5 py-0.5 text-xs font-semibold'
const BADGE = {
  blue: `${PILL} border-blue-500/50 bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300`,
  grey: `${PILL} border-zinc-300 dark:border-zinc-700 bg-zinc-100 dark:bg-zinc-800 text-zinc-600 dark:text-zinc-300`,
  amber: `${PILL} border-amber-500/50 bg-amber-50 dark:bg-amber-950/30 text-amber-700 dark:text-amber-400`,
}
const CHIP = 'rounded-md border border-zinc-300 dark:border-zinc-700 bg-zinc-100 dark:bg-zinc-800 px-2 py-0.5 font-mono text-xs text-zinc-700 dark:text-zinc-300'

/** A rule that is on or off, as a switch. */
function Rule({ checked, onChange, label, badge, hint }: {
  checked: boolean; onChange: (value: boolean) => void; label: string; badge?: ReactNode; hint: ReactNode
}) {
  return (
    <label className={`${CARD} flex cursor-pointer items-center justify-between gap-6 px-5 py-4`}>
      <span className="min-w-0">
        <span className="flex flex-wrap items-center gap-2">
          <span className="text-base font-semibold text-zinc-900 dark:text-zinc-100">{label}</span>
          {badge}
        </span>
        <span className="mt-1 block text-sm text-zinc-500 dark:text-zinc-400">{hint}</span>
      </span>
      <input type="checkbox" className="peer sr-only" checked={checked} onChange={(e) => onChange(e.target.checked)} />
      <span aria-hidden="true" className="relative h-7 w-12 shrink-0 rounded-full bg-zinc-300 transition-colors after:absolute after:left-1 after:top-1 after:h-5 after:w-5 after:rounded-full after:bg-white after:transition-transform after:content-[''] peer-checked:bg-blue-600 peer-checked:after:translate-x-5 peer-focus-visible:ring-2 peer-focus-visible:ring-blue-400 dark:bg-zinc-700" />
    </label>
  )
}

/** A number with its unit and the usual values at hand. */
function NumberCard({ id, title, badge, unit, value, onChange, presets, presetsLabel, children, hint }: {
  id: string; title: string; presetsLabel: string; badge: ReactNode; unit: string; value: string; onChange: (value: string) => void
  presets: { label: string; value: string }[]; children?: ReactNode; hint: ReactNode
}) {
  return (
    <div className={`${CARD} flex flex-col gap-4 p-5`}>
      <div className="flex items-center justify-between gap-3">
        <label htmlFor={id} className="text-lg font-semibold text-zinc-900 dark:text-zinc-100">{title}</label>
        {badge}
      </div>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3 rounded-xl border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-800 px-4 py-2.5">
          <input id={id} className="w-20 bg-transparent font-mono text-lg font-semibold text-zinc-900 outline-none dark:text-zinc-100" inputMode="numeric"
                 value={value} onChange={(e) => onChange(e.target.value)} />
          <span className="text-sm text-zinc-500 dark:text-zinc-400">{unit}</span>
        </div>
        <div className="flex flex-wrap gap-2" role="group" aria-label={presetsLabel}>
          {presets.map((preset) => (
            <button key={preset.label} type="button" aria-pressed={value.trim().toLowerCase() === preset.value.toLowerCase()} onClick={() => onChange(preset.value)}
                    className="rounded-md border border-zinc-300 dark:border-zinc-700 bg-zinc-100 dark:bg-zinc-800 px-3 py-1.5 font-mono text-sm text-zinc-700 dark:text-zinc-300 transition-colors hover:border-blue-500 aria-pressed:border-blue-500 aria-pressed:bg-blue-50 aria-pressed:text-blue-700 dark:aria-pressed:bg-blue-950/40 dark:aria-pressed:text-blue-300">
              {preset.label}
            </button>
          ))}
        </div>
      </div>
      {children}
      <p className="mt-auto text-sm text-zinc-500 dark:text-zinc-400">{hint}</p>
    </div>
  )
}

/** "All": no limit — every image of a sequence is kept. */
const ALL_IMAGES = 100000

const ORDINALS = ['1st', '2nd', '3rd', '4th']

/** The frames kept from a sequence that has more than n images — the rule of sample_sequence. */
function sampledFrames(n: number): string[] {
  if (n >= ALL_IMAGES) return ['Every image']
  if (n === 1) return ['1st']
  if (n === 2) return ['1st', 'Last']
  const head = n - 2
  const first = head <= 4 ? ORDINALS.slice(0, head) : [...ORDINALS.slice(0, 2), '…', `${head}th`]
  return [...first, 'Middle', 'Last']
}

const COUNT_KEYS: (keyof PreviewCounts)[] = ['images', 'candidates', 'sequences', 'removed_middle', 'selected']

function CountsRow({ label, counts, expanded, onToggle }: {
  label: string; counts: PreviewCounts; expanded?: boolean; onToggle?: () => void
}) {
  return (
    <tr
      className={onToggle ? 'cursor-pointer hover:bg-zinc-50 dark:hover:bg-zinc-800/50' : ''}
      onClick={onToggle} aria-expanded={onToggle ? expanded : undefined}
    >
      <td className="py-1 pr-2 font-mono">{onToggle && (expanded ? '▾ ' : '▸ ')}{label}</td>
      {COUNT_KEYS.map((k, i) => (
        <td key={k} className={`py-1 text-right ${i === COUNT_KEYS.length - 1 ? 'pl-2' : 'px-2'}`}>{counts[k].toLocaleString()}</td>
      ))}
    </tr>
  )
}

/** The numeric fields are kept as typed, so they can be briefly empty. */
type Draft = Omit<UploadCriteria, 'max_interval' | 'images_per_sequence'> & { max_interval: string; images_per_sequence: string }

function positiveInt(value: string): number | null {
  return /^\d+$/.test(value.trim()) && Number(value) >= 1 ? Number(value) : null
}

const imagesPerSequence = (value: string) => (value.trim().toLowerCase() === 'all' ? ALL_IMAGES : positiveInt(value))

function toCriteria(draft: Draft): UploadCriteria | null {
  const maxInterval = positiveInt(draft.max_interval)
  const perSequence = imagesPerSequence(draft.images_per_sequence)
  if (maxInterval === null || perSequence === null) return null
  return { ...draft, max_interval: maxInterval, images_per_sequence: perSequence }
}

function sumCounts(rows: DeploymentCounts[]): PreviewCounts {
  const totals: PreviewCounts = { images: 0, candidates: 0, sequences: 0, removed_middle: 0, selected: 0 }
  for (const row of rows) for (const k of COUNT_KEYS) totals[k] += row[k]
  return totals
}

/** The preview so far: rows arrive one deployment at a time. */
interface Preview {
  rows: DeploymentCounts[]
  status: 'running' | 'done' | 'stopped' | 'error'
  error?: string
  /** "Analyze sequences": each row also has its sequences. */
  detail: boolean
}

function downloadCsv(text: string, name: string) {
  const url = URL.createObjectURL(new Blob([text], { type: 'text/csv' }))
  const a = document.createElement('a')
  a.href = url
  a.download = name
  a.click()
  URL.revokeObjectURL(url)
}

interface Props {
  selection: Selection
  initial: UploadCriteria
  /** The criteria while valid, null whenever a field isn't. */
  onCriteriaChange: (criteria: UploadCriteria | null) => void
  /** This session's task_id, once the Selection step has saved one — lets
   * the backend cache each deployment's images/observations for the rest
   * of the session, so re-previewing after a criteria change doesn't ask
   * Trapper for them again. */
  taskId?: string
  /** How many images the last finished preview keeps — null while there is none for these criteria. */
  onEstimate?: (kept: number | null) => void
}

/** Which of the selection's images get uploaded — the same selection
 * wildintel-tools makes: sequences by time gap, humans (and optionally
 * vehicles) removed from every sequence but a deployment's first and last,
 * then a few evenly spaced images kept from each. */
export default function UploadCriteriaForm({ selection, initial, onCriteriaChange, taskId, onEstimate }: Props) {
  const [draft, setDraft] = useState<Draft>({
    ...initial, max_interval: String(initial.max_interval),
    images_per_sequence: initial.images_per_sequence >= ALL_IMAGES ? 'All' : String(initial.images_per_sequence),
  })
  const [preview, setPreview] = useState<Preview | null>(null)
  // The parts can be closed into their summary, and opened again.
  const [closed, setClosed] = useState({ sequences: false, rules: false })
  const toggle = (part: 'sequences' | 'rules') => setClosed((c) => ({ ...c, [part]: !c[part] }))
  // The deployment whose sequences are shown, when analyzing them.
  const [expanded, setExpanded] = useState<string | null>(null)
  // Aborts the running preview's request — on Stop, a criteria change or
  // leaving the step.
  const abortRef = useRef<AbortController | null>(null)

  const expert = useExpert()
  const criteria = toCriteria(draft)

  useEffect(() => {
    onCriteriaChange(toCriteria(draft))
  }, [draft, onCriteriaChange])

  useEffect(() => () => abortRef.current?.abort(), [])

  function stopPreview() {
    abortRef.current?.abort()
    abortRef.current = null
  }

  function set<K extends keyof Draft>(key: K, value: Draft[K]) {
    setDraft((d) => ({ ...d, [key]: value }))
    stopPreview()
    setPreview(null) // counted with the previous criteria
  }

  async function handlePreview(detail = false) {
    if (!criteria) return
    stopPreview()
    const controller = new AbortController()
    abortRef.current = controller
    setExpanded(null)
    setPreview({ rows: [], status: 'running', detail })
    try {
      const onRow = (row: DeploymentCounts) => setPreview((p) => (p && { ...p, rows: [...p.rows, row] }))
      if (isCamtrap(selection)) await api.camtrapPreview(selection, criteria, onRow, controller.signal, detail)
      else await api.trapperUploadPreview(selection, criteria, onRow, controller.signal, detail, taskId)
      setPreview((p) => (p && { ...p, status: 'done' }))
    } catch (e) {
      if (controller.signal.aborted) {
        setPreview((p) => (p && p.status === 'running' ? { ...p, status: 'stopped' } : p))
      } else {
        setPreview((p) => ({ rows: p?.rows ?? [], detail, status: 'error', error: e instanceof Error ? e.message : 'Could not count the images.' }))
      }
    } finally {
      if (abortRef.current === controller) abortRef.current = null
    }
  }

  const running = preview?.status === 'running'
  const totals = preview ? sumCounts(preview.rows) : null
  const estimate = preview?.status === 'done' && totals ? totals.selected : null
  useEffect(() => { onEstimate?.(estimate) }, [estimate, onEstimate])
  const total = selection.deployments.length

  const count = (n: number) => n.toLocaleString()
  const perSequence = imagesPerSequence(draft.images_per_sequence)
  const frames = sampledFrames(perSequence ?? 0)
  const kept = totals && totals.images > 0 ? (totals.selected / totals.images) * 100 : 0
  const cap = totals ? Math.max(0, totals.candidates - totals.removed_middle - totals.selected) : 0
  const removals = totals ? [
    { n: totals.images - totals.candidates, label: draft.only_classified ? 'unclassified' : 'not eligible' },
    { n: cap, label: 'sequence cap' },
    { n: totals.removed_middle, label: 'empty/human/vehicle' },
  ].filter((r) => r.n > 0) : []
  const eye = <svg aria-hidden="true" viewBox="0 0 24 24" className="h-4 w-4 fill-none stroke-current" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z" /><circle cx="12" cy="12" r="3" /></svg>
  const pulse = <svg aria-hidden="true" viewBox="0 0 24 24" className="h-4 w-4 fill-none stroke-current" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M3 12h4l3-8 4 16 3-8h4" /></svg>

  return (
    <div>
      <SectionHead
        n={1} title="Define the sequences" done={Boolean(closed.sequences && criteria)} description="Images taken close in time make a sequence: say how long a gap can be inside one, and how many images of each are sent."
        summary={closed.sequences ? `A gap over ${draft.max_interval.trim() || '?'} s starts a new sequence · ${perSequence !== null && perSequence >= ALL_IMAGES ? 'all images of each' : `${draft.images_per_sequence.trim() || '?'} images of each`}` : undefined}
        onEdit={() => toggle('sequences')} onCollapse={() => toggle('sequences')}
      />
      <div className={closed.sequences ? 'hidden' : 'mb-8 pl-11'}>
      <div className="mb-5 grid grid-cols-1 gap-4 lg:grid-cols-2">
        <NumberCard
          id="criteria-max-interval" title="Max. gap within a sequence" unit="seconds" presetsLabel="Usual gaps"
          badge={<span className={`${BADGE.blue} font-mono`}>Time threshold</span>}
          value={draft.max_interval} onChange={(v) => set('max_interval', v)}
          presets={[30, 60, 90, 120].map((n) => ({ label: `${n}s`, value: String(n) }))}
          hint="A longer gap between two consecutive images starts a new sequence."
        />
        <NumberCard
          id="criteria-per-sequence" title="Images per sequence" unit="images" presetsLabel="Usual counts"
          badge={<span className={`${BADGE.blue} font-mono`}>{perSequence !== null && perSequence >= ALL_IMAGES ? 'All images' : `Max ${draft.images_per_sequence.trim() || '?'} / seq`}</span>}
          value={draft.images_per_sequence} onChange={(v) => set('images_per_sequence', v)}
          presets={[{ label: '1', value: '1' }, { label: '3', value: '3' }, { label: '5', value: '5' }, { label: 'All', value: 'All' }]}
          hint="The first ones, one halfway to the last, and the last. Shorter sequences are kept whole."
        >
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-zinc-200 dark:border-zinc-700 bg-zinc-100/60 dark:bg-zinc-950/40 px-4 py-2.5" aria-label="Sampled frames">
            <span className="text-sm text-zinc-500 dark:text-zinc-400">Sampled frames:</span>
            <div className="flex flex-wrap gap-2">{perSequence !== null && frames.map((f, i) => <span key={`${f}${i}`} className={`${BADGE.blue} font-mono !px-2 !py-0.5`}>{f}</span>)}</div>
          </div>
        </NumberCard>
      </div>
      {!criteria && <p className="text-sm text-red-600 dark:text-red-400">Both numbers must be whole numbers of at least 1 (or All).</p>}
      </div>

      <SectionHead
        n={2} title="Observation filtering rules" done={Boolean(closed.rules)} description="What is left out of the sequences, by what the images show."
        summary={closed.rules ? ([
          draft.only_classified && 'Classified images only', draft.remove_middle_humans && 'No humans in middle sequences',
          draft.remove_middle_vehicles && 'No vehicles in middle sequences', draft.collapse_empty_sequences && 'Empty sequences collapsed',
        ].filter(Boolean).join(' · ') || 'No rule applies') : undefined}
        onEdit={() => toggle('rules')} onCollapse={() => toggle('rules')}
      />
      <div className={closed.rules ? 'hidden' : 'mb-8 space-y-3 pl-11'}>
        <Rule
          checked={draft.only_classified} onChange={(v) => set('only_classified', v)}
          label="Only classified images"
          hint={'Skip images with no observation, or only "unclassified" ones, in the source. Off, they take part in the sequences and can be uploaded; on, they are left out and the sequences get shorter.'}
        />
        <Rule
          checked={draft.remove_middle_humans} onChange={(v) => set('remove_middle_humans', v)}
          label="Remove humans from middle sequences" badge={<span className={BADGE.grey}>Privacy · Default</span>}
          hint="A deployment's first and last sequences (setting up and collecting the camera) keep them."
        />
        <Rule
          checked={draft.remove_middle_vehicles} onChange={(v) => set('remove_middle_vehicles', v)}
          label="Remove vehicles from middle sequences" badge={<span className={BADGE.amber}>Differs from wildintel-tools</span>}
          hint="Same rule, for vehicles. wildintel-tools doesn't do this — it uploads them."
        />
        <Rule
          checked={draft.collapse_empty_sequences} onChange={(v) => set('collapse_empty_sequences', v)}
          label="Collapse empty sequences" badge={<span className={BADGE.grey}>Default</span>}
          hint='A sequence left with more than one image, all of them classified "empty", is reduced to its second image.'
        />
      </div>

      <section aria-label="Live estimate" className={`${CARD} mb-8 ml-11 border-l-4 !border-l-blue-600 px-6 py-5`}>
        <div className="flex flex-wrap items-center justify-between gap-5">
          <div className="min-w-0 flex-1 basis-80">
            <div className="mb-2 flex flex-wrap items-center gap-3">
              <span className={`${BADGE.blue} uppercase`}>Live estimate</span>
              <span className="text-sm text-zinc-500 dark:text-zinc-400">Sequence &amp; image count simulation</span>
            </div>
            {preview && totals
              ? (
                <>
                  <p className="text-xl font-semibold text-zinc-900 dark:text-zinc-100">
                    {count(totals.images)} source images → <span className="text-blue-500">{count(totals.selected)}</span> images kept ({count(totals.sequences)} sequences)
                    {totals.images > 0 && <> · {(100 - kept).toFixed(1)}% reduced</>}
                    {preview.status !== 'done' && (
                      <span className="text-sm font-normal text-zinc-500 dark:text-zinc-400"> · {preview.rows.length} of {total} deployments counted</span>
                    )}
                  </p>
                  <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-zinc-200 dark:bg-zinc-700" aria-hidden="true">
                    <div className="h-full rounded-full bg-blue-600 transition-[width]" style={{ width: `${kept}%` }} />
                  </div>
                  {removals.length > 0 && (
                    <div className="mt-3 flex flex-wrap gap-2">
                      {removals.map((r) => <span key={r.label} className={CHIP}>-{count(r.n)} {r.label}</span>)}
                    </div>
                  )}
                </>
              )
              : <p className="text-base text-zinc-600 dark:text-zinc-300">Count how many images these criteria keep.</p>}
          </div>
          {running
            ? <button type="button" className={btnOutline} onClick={stopPreview}><SmallSpinner />Stop</button>
            : (
              <div className="flex flex-wrap gap-2">
                <button type="button" className={btnOutline} disabled={!criteria} onClick={() => handlePreview(false)}>
                  {eye}{preview && !preview.detail ? 'Count again' : 'Preview sequences…'}
                </button>
                {expert && (
                  <button
                    type="button" className={btnPrimary} disabled={!criteria} onClick={() => handlePreview(true)}
                    title="The preview, plus each deployment's sequences and what becomes of each image"
                  >
                    {pulse}{preview?.detail ? 'Analyze again' : 'Analyze sequences'}
                  </button>
                )}
              </div>
            )}
        </div>
        {running && (
          <p className={hintClass}>{isCamtrap(selection) ? 'Reading the package' : "Fetching each deployment's images and observations from Trapper"}, one deployment at a time — results appear as they're counted.</p>
        )}
        {preview?.status === 'stopped' && <p className={hintClass}>Stopped — only the deployments above were counted.</p>}
        {preview?.detail && preview.rows.length > 0 && (
          <div className="flex items-center justify-between gap-3 flex-wrap mt-2">
            <p className={hintClass}>Click a deployment to see its sequences; click a sequence to see its images.</p>
            <button
              type="button" className={btnOutline}
              onClick={() => downloadCsv(sequencesCsv(preview.rows), `sequences_${isCamtrap(selection) ? selection.title : selection.collection.name}.csv`)}
            >
              Download sequences (CSV)
            </button>
          </div>
        )}
        {preview?.error && <p className="text-sm text-red-600 dark:text-red-400 mt-2">{preview.error}</p>}
        {preview && totals && preview.rows.length > 0 && (
          <div className="mt-3 max-h-72 overflow-auto">
            <table className="w-full text-xs">
              <thead className="text-zinc-500 dark:text-zinc-400 text-left">
                <tr>
                  <th className="py-1 pr-2 font-medium">Deployment</th>
                  <th className="py-1 px-2 font-medium text-right">Images</th>
                  <th className="py-1 px-2 font-medium text-right" title="Public, and classified if asked">Candidates</th>
                  <th className="py-1 px-2 font-medium text-right">Sequences</th>
                  <th className="py-1 px-2 font-medium text-right" title="Humans/vehicles removed from middle sequences, or collapsed as an all-empty sequence">Removed</th>
                  <th className="py-1 pl-2 font-medium text-right">Upload</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-200 dark:divide-zinc-700">
                {preview.rows.map((d) => (
                  <Fragment key={d.deployment_id}>
                    <CountsRow
                      label={d.deployment_id} counts={d}
                      expanded={expanded === d.deployment_id}
                      onToggle={preview.detail ? () => setExpanded(expanded === d.deployment_id ? null : d.deployment_id) : undefined}
                    />
                    {preview.detail && expanded === d.deployment_id && (
                      <tr><td colSpan={6} className="pl-4"><SequencesTable deployment={d} trapperUrl={isCamtrap(selection) ? undefined : selection.url} /></td></tr>
                    )}
                  </Fragment>
                ))}
              </tbody>
              <tfoot className="border-t border-zinc-300 dark:border-zinc-600 font-semibold">
                <CountsRow label={preview.status === 'done' ? 'Total' : 'Total so far'} counts={totals} />
              </tfoot>
            </table>
          </div>
        )}
        {preview && preview.rows.length > 0 && (
          <p className={hintClass}>
            <strong>Candidates</strong> are the images that can be uploaded: their file is {isCamtrap(selection)
              ? (selection.include_private ? 'in the package' : 'marked as public in the package') : 'public in Trapper'}
            {draft.only_classified
              ? <> and they have at least one observation other than &ldquo;unclassified&rdquo;. Unclassified images are the usual difference from <strong>Images</strong>.</>
              : <> (classified or not).</>}
            {' '}Sequences are built from them, humans{draft.remove_middle_vehicles ? ' and vehicles' : ''} are then removed from all but
            each deployment&rsquo;s first and last sequence (<strong>Removed</strong>){draft.collapse_empty_sequences
              ? <>, an all-&ldquo;empty&rdquo; sequence is reduced to its second image</> : ''}, and finally up to {draft.images_per_sequence} images
            are kept from each sequence (<strong>Upload</strong>).
          </p>
        )}
      </section>
    </div>
  )
}
