import { type ReactNode, useCallback, useEffect, useRef, useState } from 'react'
import CamtrapSelectionForm from '../components/CamtrapSelectionForm'
import MediaListsEditor from '../components/MediaListsEditor'
import OptionCards from '../components/OptionCards'
import TaskCard, { ArrowIcon, LineIcon, taskCard } from '../components/TaskCard'
import { PAGE_CLASS, PageTitle } from '../components/PageBar'
import StepBar from '../components/StepBar'
import { TRAIL_ICONS, usePageTrail } from '../components/Trail'
import type { Option } from '../components/OptionCards'
import TrapperSelectionForm from '../components/TrapperSelectionForm'
import ExportClassificationsPage from './ExportClassificationsPage'
import UtilsPage from './UtilsPage'
import UploadCriteriaForm from '../components/UploadCriteriaForm'
import UploadRunPanel from '../components/UploadRunPanel'
import ZooniverseDestinationForm from '../components/ZooniverseDestinationForm'
import { useExpert } from '../lib/preferences'
import { api } from '../api'
import { DEFAULT_CRITERIA, isCamtrap } from '../types'
import type { CamtrapSelection, Selection, SessionSummary, SourceType, Task, TrapperSelection, UploadCriteria, ZooniverseDestination } from '../types'

// The task choice (step 0) isn't one of them: the indicator starts at Source.
const STEP_LABELS = ['Source', 'Images', 'Filters', 'Zooniverse', 'Upload']
/** What each step is for, said beside the path in the header. */
const STEP_DESCRIPTIONS = [
  'Where the images come from', 'Which images to send', 'Which images of each sequence are kept', 'The project and subject set they go to',
  'Send them',
]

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
    icon: <><path d="M20 16.2A4.5 4.5 0 0 0 17.5 8h-1.8A7 7 0 1 0 4 14.9" /><path d="M12 12v9M8 16l4-4 4 4" /></>,
  },
  {
    value: 'download', title: 'Retrieve classifications', subtitle: 'Bring the volunteers’ work back',
    description: 'Turn the classifications volunteers made in a Zooniverse workflow into a CSV of observations for Trapper.',
    icon: <><path d="M20 16.2A4.5 4.5 0 0 0 17.5 8h-1.8A7 7 0 1 0 4 14.9" /><path d="M12 12v9M8 17l4 4 4-4" /></>,
  },
]
const UTILS_ICON = <path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z" />

const SOURCE_OPTIONS: Option<SourceType>[] = [
  { value: 'trapper', emoji: '🌐', title: 'Trapper Instance', description: 'Upload the images of a Trapper collection, chosen by research project, classification project and deployment.', available: true },
  { value: 'camtrapdp', emoji: '📦', title: 'Camtrap DP package', description: 'Upload the images of a Camtrap DP package, from a folder of this computer or from the address of its zip.', available: true },
]

function PackageSelectionSummary({ selection }: { selection: CamtrapSelection }) {
  return (
    <div className="p-4 rounded-lg border border-zinc-200 dark:border-zinc-700">
      <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm">
        <dt className="text-zinc-500 dark:text-zinc-400">Camtrap DP</dt>
        <dd className="text-zinc-800 dark:text-zinc-200">{selection.title}</dd>
        <dt className="text-zinc-500 dark:text-zinc-400">{selection.source === 'folder' ? 'Folder' : 'Address'}</dt>
        <dd className="text-zinc-800 dark:text-zinc-200 font-mono break-all">{selection.location}</dd>
        <dt className="text-zinc-500 dark:text-zinc-400">Not public images</dt>
        <dd className="text-zinc-800 dark:text-zinc-200">{selection.include_private ? 'Uploaded too' : 'Left out'}</dd>
        <dt className="text-zinc-500 dark:text-zinc-400">Deployments</dt>
        <dd className="text-zinc-800 dark:text-zinc-200">
          {selection.deployments.length} selected
          <div className="font-mono text-xs text-zinc-500 dark:text-zinc-400 mt-1">{selection.deployments.join(', ')}</div>
        </dd>
      </dl>
    </div>
  )
}

function SelectionSummary({ selection }: { selection: Selection }) {
  if (isCamtrap(selection)) return <PackageSelectionSummary selection={selection} />
  return (
    <div className="p-4 rounded-lg border border-zinc-200 dark:border-zinc-700">
      <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm">
        <dt className="text-zinc-500 dark:text-zinc-400">Trapper</dt>
        <dd className="text-zinc-800 dark:text-zinc-200 font-mono break-all">{selection.url}</dd>
        <dt className="text-zinc-500 dark:text-zinc-400">Research project</dt>
        <dd className="text-zinc-800 dark:text-zinc-200">{selection.research_project.name}</dd>
        <dt className="text-zinc-500 dark:text-zinc-400">Classification project</dt>
        <dd className="text-zinc-800 dark:text-zinc-200">{selection.classification_project.name}</dd>
        <dt className="text-zinc-500 dark:text-zinc-400">Collection</dt>
        <dd className="text-zinc-800 dark:text-zinc-200">{selection.collection.name}</dd>
        <dt className="text-zinc-500 dark:text-zinc-400">Deployments</dt>
        <dd className="text-zinc-800 dark:text-zinc-200">
          {selection.all_deployments ? `All ${selection.deployments.length}` : `${selection.deployments.length} selected`}
          {selection.deployments.every((d) => d.image_count != null) && (
            <span className="text-zinc-500 dark:text-zinc-400">
              {' '}· {selection.deployments.reduce((sum, d) => sum + (d.image_count ?? 0), 0).toLocaleString()} images
            </span>
          )}
          <div className="font-mono text-xs text-zinc-500 dark:text-zinc-400 mt-1">
            {selection.deployments.map((d) => d.deployment_id).join(', ')}
          </div>
        </dd>
      </dl>
    </div>
  )
}

function DestinationSummary({ destination }: { destination: ZooniverseDestination }) {
  return (
    <div className="mt-4 p-4 rounded-lg border border-zinc-200 dark:border-zinc-700">
      <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm">
        <dt className="text-zinc-500 dark:text-zinc-400">Zooniverse project</dt>
        <dd className="text-zinc-800 dark:text-zinc-200">
          {destination.project.name} <span className="text-zinc-500 dark:text-zinc-400 font-mono text-xs">{destination.project.slug}</span>
        </dd>
        <dt className="text-zinc-500 dark:text-zinc-400">Subject set</dt>
        <dd className="text-zinc-800 dark:text-zinc-200 font-mono break-all">{destination.subject_set_name}</dd>
      </dl>
    </div>
  )
}

function CriteriaSummary({ criteria }: { criteria: UploadCriteria }) {
  const removed = [criteria.remove_middle_humans && 'humans', criteria.remove_middle_vehicles && 'vehicles'].filter(Boolean)
  return (
    <div className="mt-4 p-4 rounded-lg border border-zinc-200 dark:border-zinc-700">
      <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm">
        <dt className="text-zinc-500 dark:text-zinc-400">Sequences</dt>
        <dd className="text-zinc-800 dark:text-zinc-200">
          Gap over {criteria.max_interval} s starts a new one · {criteria.images_per_sequence} images each
        </dd>
        <dt className="text-zinc-500 dark:text-zinc-400">Images</dt>
        <dd className="text-zinc-800 dark:text-zinc-200">{criteria.only_classified ? 'Classified only' : 'Classified or not'}</dd>
        <dt className="text-zinc-500 dark:text-zinc-400">Middle sequences</dt>
        <dd className="text-zinc-800 dark:text-zinc-200">{removed.length ? `Without ${removed.join(' or ')}` : 'Nothing removed'}</dd>
        <dt className="text-zinc-500 dark:text-zinc-400">Empty sequences</dt>
        <dd className="text-zinc-800 dark:text-zinc-200">
          {criteria.collapse_empty_sequences ? 'Collapsed to their second image' : 'Kept whole'}
        </dd>
      </dl>
    </div>
  )
}

interface Props {
  /** A session left unfinished by an earlier run (see ResumeSessionsPage) —
   * the wizard lands on the step after the one it had reached. */
  resumeSession?: SessionSummary
  /** Whether there is something under way that going to the first page would leave. */
  onProgressChange?: (active: boolean) => void
}

export default function WizardPage({ resumeSession, onProgressChange }: Props) {
  const expert = useExpert()
  // The Filters step is for experts: in normal mode the settings' criteria apply.
  const visibleSteps = [1, 2, 3, 4, 5].filter((n) => expert || n !== 3)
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
  usePageTrail({
    active: !utilsOpen,
    ...(exportOpen
      ? { title: 'Retrieve classifications', icon: TRAIL_ICONS.download, description: 'Zooniverse classifications, as Trapper observations' }
      : step > 0
        ? { title: STEP_LABELS[step - 1], parents: ['Upload images'], icon: TRAIL_ICONS.upload, description: STEP_DESCRIPTIONS[step - 1] }
        : { title: 'Choose a task', description: 'What to do with your camera-trap images' }),
  })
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
          </>
        )}

        {/* ── Step 0: task ── */}
        {step === 0 && (
          <div>
            <PageTitle title="What do you want to do?" description="Choose one of the following." />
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
            <h4 className="text-lg font-semibold mb-1">Where are the images?</h4>
            <p className="text-zinc-500 dark:text-zinc-400 mb-6 text-sm">Choose where the images to upload come from.</p>
            <OptionCards
              options={SOURCE_OPTIONS} selected={source}
              onChoose={(value) => {
                setSource(value)
                if (value === 'camtrapdp') setPackageFormShown(true)
                else setTrapperFormShown(true)
                setError(null)
                setStep(2)
              }}
            />
          </div>
        )}

        {/* ── Step 2: images (Trapper) ── */}
        {trapperFormShown && (
          <div className={step === 2 && source === 'trapper' ? '' : 'hidden'}>
            <h4 className="text-lg font-semibold mb-1">Choose the images</h4>
            <p className="text-zinc-500 dark:text-zinc-400 mb-6 text-sm">
              Pick the research project, classification project, collection and deployments whose images will be
              uploaded, from the Trapper account saved in the settings.
            </p>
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
            <h4 className="text-lg font-semibold mb-1">Choose the images</h4>
            <p className="text-zinc-500 dark:text-zinc-400 mb-6 text-sm">
              Load a <a className="underline" href="https://camtrap-dp.tdwg.org/" target="_blank" rel="noreferrer">Camtrap DP</a> package
              and pick the deployments whose images will be uploaded.
            </p>
            <CamtrapSelectionForm onSelectionChange={handlePackageChange} />
            {error && <p className="mt-4 text-sm text-red-600 dark:text-red-400">{error}</p>}
          </div>
        )}

        {/* ── Step 3: filters ── */}
        {step === 3 && expert && session && (
          <div>
            <h4 className="text-lg font-semibold mb-1">Choose which images to upload</h4>
            <p className="text-zinc-500 dark:text-zinc-400 mb-6 text-sm">
              Each deployment's images are grouped into sequences by time, and only a few of each sequence are uploaded.
            </p>
            <div className="mb-6"><SelectionSummary selection={session.selection} /></div>
            {defaultsLoaded && (
              <UploadCriteriaForm
                selection={session.selection} initial={criteria ?? defaultCriteria} onCriteriaChange={handleCriteriaChange}
                taskId={session.task_id}
              />
            )}
            {error && <p className="mt-4 text-sm text-red-600 dark:text-red-400">{error}</p>}
          </div>
        )}

        {/* ── Step 4: Zooniverse destination ── */}
        {zooniverseFormShown && session && (
          <div className={step === 4 ? '' : 'hidden'}>
            <h4 className="text-lg font-semibold mb-1">Where to upload them</h4>
            <p className="text-zinc-500 dark:text-zinc-400 mb-6 text-sm">
              Pick the project and the subject set the images go to, from the Zooniverse account saved in the settings.
            </p>
            <ZooniverseDestinationForm
              // A new collection means a new default subject set name.
              key={isCamtrap(session.selection) ? session.selection.location : `${session.selection.research_project.pk}-${session.selection.collection.pk}`}
              selection={session.selection} initial={session.destination} onDestinationChange={handleDestinationChange}
            />
            {error && <p className="mt-4 text-sm text-red-600 dark:text-red-400">{error}</p>}
          </div>
        )}

        {/* ── Step 5: upload ── */}
        {step === 5 && session && (
          <div>
            <h4 className="text-lg font-semibold mb-1">Upload to Zooniverse</h4>
            <p className="text-zinc-500 dark:text-zinc-400 mb-6 text-sm">
              All of this is saved in this session — you can close the app and resume it later.
            </p>
            <SelectionSummary selection={session.selection} />
            {session.criteria && <CriteriaSummary criteria={session.criteria} />}
            {session.destination && <DestinationSummary destination={session.destination} />}
            {/* Its lists are of Trapper media ids. */}
            {expert && !isCamtrap(session.selection) && <MediaListsEditor session={session} onSaved={setSession} />}
          <div className="mt-6"><UploadRunPanel session={session} /></div>
          </div>
        )}

        {/* Navigation */}
        {step > 0 && (
          <div className="flex justify-between items-start mt-10">
            <button type="button" className={btnOutline} onClick={handleBack}>Back</button>

            {step === 2 && (
              <button type="button" className={btnPrimary} disabled={!chosenImages || saving} onClick={handleSaveSelection}>
                {saving && <SmallSpinner />}
                {saving ? 'Saving…' : 'Next'}
              </button>
            )}
            {step === 3 && (
              <button type="button" className={btnPrimary} disabled={!criteria || saving} onClick={handleSaveCriteria}>
                {saving && <SmallSpinner />}
                {saving ? 'Saving…' : 'Next'}
              </button>
            )}
            {step === 4 && (
              <button type="button" className={btnPrimary} disabled={!destination || saving} onClick={handleSaveDestination}>
                {saving && <SmallSpinner />}
                {saving ? 'Saving…' : 'Next'}
              </button>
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
