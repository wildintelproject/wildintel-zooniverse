// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { type ReactNode, useCallback, useEffect, useRef, useState } from 'react'
import CamtrapSelectionForm from '../components/CamtrapSelectionForm'
import MediaListsEditor, { MEDIA_LISTS_INTRO } from '../components/MediaListsEditor'
import SectionHead from '../components/SectionHead'
import BackButton from '../components/BackButton'
import TaskCard, { ArrowIcon, LineIcon, UtilityCard, taskCard } from '../components/TaskCard'
import { PAGE_CLASS, PageTitle, StepHeading } from '../components/PageBar'
import QuickGuide, { QuickGuideButton } from '../components/QuickGuide'
import StepBar from '../components/StepBar'
import { TRAIL_ICONS, usePageTrail, useTrail } from '../components/Trail'
import TrapperSelectionForm from '../components/TrapperSelectionForm'
import ExportClassificationsPage from './ExportClassificationsPage'
import UtilsPage from './UtilsPage'
import UploadCriteriaForm from '../components/UploadCriteriaForm'
import UploadRunPanel from '../components/UploadRunPanel'
import { ChoicesBar, RunPlan } from '../components/RunSummary'
import ZooniverseDestinationForm from '../components/ZooniverseDestinationForm'
import { useExpert } from '../lib/preferences'
import { api } from '../api'
import { DEFAULT_CRITERIA, isCamtrap } from '../types'
import type { CamtrapSelection, Selection, SessionSummary, SourceType, Task, TrapperSelection, UploadCriteria, ZooniverseDestination } from '../types'

// The task choice (step 0) isn't one of them: the indicator starts at Source.
const STEP_LABELS = ['Source', 'Images', 'Filters', 'Zooniverse', 'Review and upload']
/** The step a resumed session lands on — the one after the last it saved. */
const RESUME_STEP: Record<SessionSummary['phase'], number> = { selected: 3, filtered: 4, destination: 5, uploading: 5 }

const btnOutline = 'px-4 py-2 text-sm border border-zinc-300 dark:border-zinc-600 text-zinc-700 dark:text-zinc-300 rounded hover:bg-zinc-100 dark:hover:bg-zinc-700 transition-colors disabled:opacity-50'
const btnPrimary = 'px-6 py-2 text-sm bg-blue-600 text-white rounded hover:bg-blue-700 transition-colors disabled:opacity-40 disabled:cursor-not-allowed disabled:hover:bg-blue-600 flex items-center gap-2'

function SmallSpinner() {
  return <div className="w-4 h-4 border border-white/60 border-t-white rounded-full animate-spin" />
}

/** What the menu does, in the order of the work: the images go up first, and their classifications come back later. */
const TASKS: { value: Task; title: string; subtitle: string; description: string; icon: ReactNode }[] = [
  {
    value: 'upload', title: 'Upload images to Zooniverse', subtitle: 'Send camera-trap images to a project',
    description: 'Pick the images of a Trapper collection or of a Camtrap DP package, choose which of each sequence are kept and send them to a Zooniverse project, as a new subject set.',
    icon: TRAIL_ICONS.upload,
  },
  {
    value: 'download', title: 'Retrieve classifications', subtitle: 'Bring the volunteers’ work back',
    description: 'Turn the classifications volunteers made in a Zooniverse workflow into a CSV of observations for Trapper.',
    icon: TRAIL_ICONS.download,
  },
]
const UTILS_ICON = TRAIL_ICONS.utils

const SOURCE_OPTIONS: { value: SourceType; title: string; description: string; icon: ReactNode }[] = [
  { value: 'trapper', title: 'Trapper Instance', icon: TRAIL_ICONS.trapper, description: 'Upload the images of a Trapper collection, chosen by research project, classification project and deployment.' },
  { value: 'camtrapdp', title: 'Camtrap DP package', icon: TRAIL_ICONS.camtrapdp, description: 'Upload the images of a Camtrap DP package, from a folder of this computer or from the address of its zip.' },
]

interface Props {
  /** A session left unfinished by an earlier run (see ResumeSessionsPage) —
   * the wizard lands on the step after the one it had reached. */
  resumeSession?: SessionSummary
  /** Whether there is something under way that going to the first page would leave. */
  onProgressChange?: (active: boolean) => void
}

/** What the media lists say, in a line. */
function mediaListsSummary(lists: { include: number[] | null; exclude: number[] } | null | undefined): string {
  const parts = [
    lists?.include != null && `Only ${lists.include.length.toLocaleString()} listed image(s)`,
    lists && lists.exclude.length > 0 && `Never ${lists.exclude.length.toLocaleString()} listed image(s)`,
  ].filter(Boolean)
  return parts.length ? parts.join(' · ') : 'No list: every image that passes the filters'
}

export default function WizardPage({ resumeSession, onProgressChange }: Props) {
  const expert = useExpert()
  // The Filters step is for experts: in normal mode the settings' criteria apply.
  const visibleSteps = [1, 2, 3, 4, 5].filter((n) => expert || n !== 3)
  const [guideOpen, setGuideOpen] = useState(false)
  // Where the run of the last step is: once it begins, nothing but it is shown.
  // The media lists, closed into what they say.
  const [mediaListsClosed, setMediaListsClosed] = useState(false)
  const [runPhase, setRunPhase] = useState<'idle' | 'running' | 'over'>('idle')
  // The images the Filters step's preview says are kept, once it has counted them.
  const [keptImages, setKeptImages] = useState<number | null>(null)
  const [step, setStep] = useState(resumeSession ? RESUME_STEP[resumeSession.phase] : 0)
  const [source, setSource] = useState<SourceType | null>(resumeSession?.source_type ?? null)
  // The Trapper form's own current selection (null until complete)...
  const [selection, setSelection] = useState<TrapperSelection | null>(null)
  // The package form's, likewise.
  const [packageSelection, setPackageSelection] = useState<CamtrapSelection | null>(null)
  const [packageFormShown, setPackageFormShown] = useState(resumeSession?.source_type === 'camtrapdp')
  // ...and the one actually saved into this run's session.
  const [session, setSession] = useState<SessionSummary | null>(resumeSession ?? null)
  // The Trapper form stays mounted once first shown (just hidden on other
  // steps), so going Back to it never loses what was already chosen.
  const [trapperFormShown, setTrapperFormShown] = useState(resumeSession?.source_type === 'trapper')
  // The criteria form's own current criteria (null while a field is
  // invalid) — kept here so going Back doesn't lose them.
  const [criteria, setCriteria] = useState<UploadCriteria | null>(resumeSession?.criteria ?? DEFAULT_CRITERIA)
  // What a new run's criteria start from: the settings page's own (the
  // built-in defaults if they can't be read). The criteria form waits for
  // them, so it never starts from the wrong ones.
  const [defaultCriteria, setDefaultCriteria] = useState<UploadCriteria>(DEFAULT_CRITERIA)
  const [defaultsLoaded, setDefaultsLoaded] = useState(false)
  // The Zooniverse form's own destination (null until complete). The form
  // stays mounted once first shown, like the Trapper one, so going Back to
  // it keeps the connection and choices.
  const [destination, setDestination] = useState<ZooniverseDestination | null>(null)
  const [zooniverseFormShown, setZooniverseFormShown] = useState(resumeSession?.phase === 'filtered')
  const [saving, setSaving] = useState(false)
  // The utilities screen, reached from the first step — shown in place of
  // the wizard, which stays mounted.
  const [utilsOpen, setUtilsOpen] = useState(false)
  // Likewise the Retrieve classifications task — a page of its own.
  const [exportOpen, setExportOpen] = useState(false)

  // Past the task choice, or in a screen of its own: leaving would lose it (a saved session can be resumed).
  const inProgress = step > 0 || utilsOpen || exportOpen
  // Where the header says we are; the utilities say it themselves.
  const onMenu = !utilsOpen && !exportOpen && step === 0
  usePageTrail({
    active: !utilsOpen && !onMenu,
    ...(exportOpen
      ? { title: 'Retrieve classifications', icon: TRAIL_ICONS.download }
      : { title: 'Upload images', icon: TRAIL_ICONS.upload }),
  })
  // The menu is the first step of every path, and the only one of its own.
  useTrail(onMenu ? [{ label: 'Menu', icon: TRAIL_ICONS.menu }] : null)
  useEffect(() => { onProgressChange?.(inProgress) }, [inProgress, onProgressChange])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    api.getSettings()
      .then((settings) => {
        if (cancelled) return
        setDefaultCriteria(settings.SEQUENCES)
        // Unless a resumed run brought its own.
        if (!resumeSession?.criteria) setCriteria(settings.SEQUENCES)
      })
      .catch(() => {})
      .finally(() => { if (!cancelled) setDefaultsLoaded(true) })
    return () => { cancelled = true }
  }, [resumeSession])

  const handleSelectionChange = useCallback((value: TrapperSelection | null) => setSelection(value), [])
  const handlePackageChange = useCallback((value: CamtrapSelection | null) => setPackageSelection(value), [])
  const chosenImages: Selection | null = source === 'camtrapdp' ? packageSelection : selection
  const handleCriteriaChange = useCallback((value: UploadCriteria | null) => setCriteria(value), [])
  const handleDestinationChange = useCallback((value: ZooniverseDestination | null) => setDestination(value), [])

  async function handleSaveSelection() {
    if (!chosenImages) return
    setSaving(true)
    setError(null)
    try {
      const saved = await api.saveSelection(chosenImages, session?.task_id)
      setSession(saved)
      if (expert) setStep(3)
      else await applyDefaultCriteria(saved)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not save the selection.')
    } finally {
      setSaving(false)
    }
  }

  /** Normal mode has no Filters step: the criteria the settings give are the run's, and the next step comes. */
  async function applyDefaultCriteria(from: SessionSummary) {
    setSession(await api.saveCriteria(from.task_id, criteria ?? defaultCriteria))
    setZooniverseFormShown(true)
    setStep(4)
  }

  // A session resumed at the Filters step, in normal mode, gets the default criteria and goes on.
  const skippingFilters = useRef(false)
  useEffect(() => {
    if (expert || step !== 3 || !session || !defaultsLoaded || skippingFilters.current) return
    skippingFilters.current = true
    applyDefaultCriteria(session)
      .catch((e) => { setStep(2); setError(e instanceof Error ? e.message : 'Could not save the criteria.') })
      .finally(() => { skippingFilters.current = false })
    // eslint-disable-next-line react-hooks/exhaustive-deps -- when the step is reached
  }, [expert, step, session, defaultsLoaded])

  async function handleSaveCriteria() {
    if (!criteria || !session) return
    setSaving(true)
    setError(null)
    try {
      setSession(await api.saveCriteria(session.task_id, criteria))
      setZooniverseFormShown(true)
      setStep(4)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not save the criteria.')
    } finally {
      setSaving(false)
    }
  }

  async function handleSaveDestination() {
    if (!destination || !session) return
    setSaving(true)
    setError(null)
    try {
      setSession(await api.saveDestination(session.task_id, destination))
      setStep(5)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not save the destination.')
    } finally {
      setSaving(false)
    }
  }

  function handleBack() {
    setError(null)
    // A resumed session's Zooniverse form mounts on first reaching its step.
    if (step === 5) setZooniverseFormShown(true)
    // Without the Filters step, Back from the next one goes to the images.
    setStep((s) => (!expert && s === 4 ? 2 : s - 1))
  }

  function handleStartOver() {
    setStep(0)
    setSource(null)
    setSelection(null)
    setPackageSelection(null)
    setPackageFormShown(false)
    setSession(null)
    setCriteria(defaultCriteria)
    setDestination(null)
    setZooniverseFormShown(false)
    setTrapperFormShown(false)
    setError(null)
  }

  /** After an upload: a new one, from the first step. */
  function handleUploadMore() {
    handleStartOver()
    setStep(1)
  }

  // The title of the step it is on, said under the progress bar.
  const heading: { title: string; description?: ReactNode } = ({
    1: { title: 'Where are the images?', description: 'Choose where the images to upload come from.' },
    2: source === 'camtrapdp'
      ? { title: 'Choose the images', description: <>Load a <a className="underline" href="https://camtrap-dp.tdwg.org/" target="_blank" rel="noreferrer">Camtrap DP</a> package and pick the deployments whose images will be uploaded.</> }
      : { title: 'Choose the images', description: 'Pick the research project, classification project, collection and deployments whose images will be uploaded, from the Trapper account saved in the settings.' },
    3: { title: 'Choose which images to upload', description: 'Each deployment’s images are grouped into sequences by time, and only a few of each sequence are uploaded.' },
    4: { title: 'Where to upload them', description: 'Pick the project and the subject set the images go to, from the Zooniverse account saved in the settings.' },
    5: { title: 'Review and upload', description: runPhase === 'idle' ? 'Review what is going to be done before you upload: the images, the criteria and where they will go. If something is wrong, go Back and change it.' : undefined },
  } as Record<number, { title: string; description?: ReactNode }>)[step] ?? { title: 'Upload images to Zooniverse', description: 'Send camera-trap images to a Zooniverse project, as a new subject set.' }

  return (
    <div className={PAGE_CLASS}>
      {utilsOpen && <UtilsPage onBack={() => setUtilsOpen(false)} />}
      {exportOpen && <ExportClassificationsPage onBack={() => setExportOpen(false)} />}
      <div className={utilsOpen || exportOpen ? 'hidden' : ''}>
        {/* Step indicator — not on the first screen: nothing has started yet */}
        {step > 0 && (
          <>
            <PageTitle title="Upload images to Zooniverse" description="Send camera-trap images to a Zooniverse project, as a new subject set." />
            <StepBar labels={visibleSteps.map((n) => STEP_LABELS[n - 1])} current={visibleSteps.indexOf(step)} />
            {/* What was chosen in the steps before: the images, and from the Zooniverse step the criteria. */}
            {(step === 3 || step === 4) && session && <ChoicesBar selection={session.selection} criteria={step === 4 ? session.criteria : null} />}
            {/* The step's own title, under the progress bar. */}
            <StepHeading title={heading.title} description={heading.description} />
          </>
        )}

        {/* ── Step 0: task ── */}
        {step === 0 && (
          <div>
            <PageTitle title="What do you want to do?" description="Choose one of the following." label="Menu actions"
                       actions={<QuickGuideButton expanded={guideOpen} onClick={() => setGuideOpen(true)} />} />
            {guideOpen && <QuickGuide onClose={() => setGuideOpen(false)} />}
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {TASKS.map((t, i) => (
                <TaskCard
                  key={t.value} number={i + 1} icon={t.icon} title={t.title} subtitle={t.subtitle} description={t.description}
                  onClick={() => {
                    // Retrieving classifications is a page of its own, not the wizard's steps.
                    if (t.value === 'download') setExportOpen(true)
                    else setStep(1)
                  }}
                />
              ))}
            </div>
            <button type="button" onClick={() => setUtilsOpen(true)} className={`${taskCard} mt-4 w-full flex items-center gap-4 px-5 py-4 text-left`}>
              <span className="w-10 h-10 flex items-center justify-center rounded-xl bg-zinc-200 text-zinc-600 dark:bg-zinc-800 dark:text-zinc-300 shrink-0"><LineIcon>{UTILS_ICON}</LineIcon></span>
              <span className="flex-1 min-w-0">
                <strong className="block text-sm text-zinc-900 dark:text-zinc-100">Utils</strong>
                <span className="block text-xs text-zinc-500 dark:text-zinc-400">Maintenance and checks: update metadata, download subject sets, validation &amp; audit, subjects.</span>
              </span>
              <span className="inline-flex items-center gap-2 px-4 h-9 rounded-lg bg-zinc-200 dark:bg-zinc-800 text-sm font-medium text-zinc-800 dark:text-zinc-200 shrink-0">Open utilities <ArrowIcon /></span>
            </button>
          </div>
        )}

        {/* ── Step 1: source ── */}
        {step === 1 && (
          <div>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              {SOURCE_OPTIONS.map((o) => (
                <UtilityCard
                  key={o.value} icon={o.icon} title={o.title} description={o.description}
                  onClick={() => {
                    setSource(o.value)
                    if (o.value === 'camtrapdp') setPackageFormShown(true)
                    else setTrapperFormShown(true)
                    setError(null)
                    setStep(2)
                  }}
                />
              ))}
            </div>
          </div>
        )}

        {/* ── Step 2: images (Trapper) ── */}
        {trapperFormShown && (
          <div className={step === 2 && source === 'trapper' ? '' : 'hidden'}>
            <TrapperSelectionForm
              onSelectionChange={handleSelectionChange} useSavedConnection
              classificationHint="Its approved classifications decide which images are sent to Zooniverse."
            />
            {error && <p className="mt-4 text-sm text-red-600 dark:text-red-400">{error}</p>}
          </div>
        )}

        {/* ── Step 2: images (Camtrap DP) ── */}
        {packageFormShown && (
          <div className={step === 2 && source === 'camtrapdp' ? '' : 'hidden'}>
            <CamtrapSelectionForm onSelectionChange={handlePackageChange} />
            {error && <p className="mt-4 text-sm text-red-600 dark:text-red-400">{error}</p>}
          </div>
        )}

        {/* ── Step 3: filters ── */}
        {step === 3 && expert && session && (
          <div>
            {defaultsLoaded && (
              <UploadCriteriaForm
                selection={session.selection} initial={criteria ?? defaultCriteria} onCriteriaChange={handleCriteriaChange}
                taskId={session.task_id} onEstimate={setKeptImages}
              />
            )}
            {/* Its lists are of Trapper media ids. */}
            {!isCamtrap(session.selection) && (
              <>
                <SectionHead
                  n={3} title="Media lists" description={MEDIA_LISTS_INTRO}
                  summary={mediaListsClosed ? mediaListsSummary(session.media_lists) : undefined}
                  onEdit={() => setMediaListsClosed(false)} onCollapse={() => setMediaListsClosed(true)}
                />
                <div className={mediaListsClosed ? 'hidden' : 'pl-11'}><MediaListsEditor session={session} onSaved={setSession} /></div>
              </>
            )}
            {error && <p className="mt-4 text-sm text-red-600 dark:text-red-400">{error}</p>}
          </div>
        )}

        {/* ── Step 4: Zooniverse destination ── */}
        {zooniverseFormShown && session && (
          <div className={step === 4 ? '' : 'hidden'}>
            <ZooniverseDestinationForm
              // A new collection means a new default subject set name.
              key={isCamtrap(session.selection) ? session.selection.location : `${session.selection.research_project.pk}-${session.selection.collection.pk}`}
              selection={session.selection} initial={session.destination} onDestinationChange={handleDestinationChange} expectedImages={keptImages}
            />
            {error && <p className="mt-4 text-sm text-red-600 dark:text-red-400">{error}</p>}
          </div>
        )}

        {/* ── Step 5: upload ── */}
        {step === 5 && session && (
          <div>
            {runPhase === 'idle' && (
              <>
                <RunPlan selection={session.selection} criteria={session.criteria ?? null} destination={session.destination ?? null} />
              </>
            )}
          <div className="mt-6"><UploadRunPanel session={session} onNext={handleUploadMore} onMenu={handleStartOver} onPhase={setRunPhase} /></div>
          </div>
        )}

        {/* Navigation */}
        {step > 0 && !(step === 5 && runPhase !== 'idle') && (
          <div className="flex justify-between items-start mt-10">
            <BackButton onClick={handleBack} />

            {step === 2 && (
              <button type="button" className={btnPrimary} disabled={!chosenImages || saving} onClick={handleSaveSelection}>
                {saving && <SmallSpinner />}
                {saving ? 'Saving…' : 'Next'}
              </button>
            )}
            {step === 3 && (
              <button type="button" className={btnPrimary} disabled={!criteria || saving} onClick={handleSaveCriteria}>
                {saving && <SmallSpinner />}
                {saving ? 'Saving…' : `Next: Zooniverse setup${keptImages === null ? '' : ` (${keptImages.toLocaleString()} images)`} →`}
              </button>
            )}
            {step === 4 && (
              <div className="flex flex-wrap items-center justify-end gap-4">
                {destination && (
                  <span className="text-sm text-zinc-500 dark:text-zinc-400">
                    Ready: <strong className="text-zinc-900 dark:text-zinc-100">{destination.project.name}</strong> → <span className="font-mono">{destination.subject_set_name}</span>
                  </span>
                )}
                <button type="button" className={btnPrimary} disabled={!destination || saving} onClick={handleSaveDestination}>
                  {saving && <SmallSpinner />}
                  {saving ? 'Saving…' : 'Next →'}
                </button>
              </div>
            )}
            {step === 5 && (
              <button type="button" className={btnOutline} onClick={handleStartOver}>Start over</button>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
