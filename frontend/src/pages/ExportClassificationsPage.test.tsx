// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { act, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { api } from '../api'
import ExportClassificationsPage from './ExportClassificationsPage'
import type { ExportEvent, ExportResult } from '../types'
import { PreferencesContext, preferencesWith } from '../lib/preferences'
import { CLASSIFICATION_PROJECTS, COLLECTIONS, DEPLOYMENTS, RESEARCH_PROJECTS, ZOONIVERSE_PROJECTS } from '../test/fixtures'

vi.mock('../api', () => ({
  api: {
    zooniverseGetConfig: vi.fn(),
    zooniverseTestConnection: vi.fn(),
    zooniverseProjects: vi.fn(),
    zooniverseSubjectSets: vi.fn(),
    zooniverseWorkflows: vi.fn(),
    zooniverseWorkflowExport: vi.fn(),
    exportClassifications: vi.fn(),
    importToTrapper: vi.fn(),
    openExportFolder: vi.fn(),
    trapperGetConfig: vi.fn(),
    trapperTestConnection: vi.fn(),
    trapperResearchProjects: vi.fn(),
    trapperClassificationProjects: vi.fn(),
    trapperCollections: vi.fn(),
    trapperDeployments: vi.fn(),
  },
}))

const mockedApi = vi.mocked(api)

const RESULT: ExportResult = {
  workflow: { id: 29186, name: 'Doñana National Park' },
  subjects: 5, trapper_media: 3, exported: 2, observations: 2, rows: 3,
  skipped: { not_in_trapper: 1, no_media_id: 1, no_valid_classifications: 1, no_decision: 0 },
  samples: { not_in_trapper: [502], no_media_id: [503], no_valid_classifications: [504] },
  files: [{ path: '/exports/observations_wf29186_cp10_col33_20260926-100000.csv', rows: 3, bytes: 900 }],
  zoo_annotations_file: { path: '/exports/zoo_annotations_observations_wf29186.csv', rows: 4, bytes: 300 },
  raw_export_file: { path: '/exports/wf29186_cp10_col33_20260926-100000/zooniverse_classifications_wf29186_20260926-100000.csv', bytes: 5 * 1024 * 1024 },
  output_dir: '/exports',
  run_dir: '/exports/wf29186_cp10_col33_20260926-100000',
  trapper_import_url: 'https://trapper.example.org/media_classification/classification/import/',
}

function controlledExport() {
  const handle = { send: (_e: ExportEvent) => {}, finish: () => {} }
  mockedApi.exportClassifications.mockImplementation((_c, _wf, _sel, _opts, onEvent, signal) => new Promise<void>((resolve, reject) => {
    handle.send = (event) => act(() => onEvent(event))
    handle.finish = () => act(resolve)
    signal?.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')))
  }))
  return handle
}

beforeEach(() => {
  vi.clearAllMocks()
  mockedApi.zooniverseGetConfig.mockResolvedValue({ user_name: 'SimSan', has_password: true })
  mockedApi.zooniverseTestConnection.mockResolvedValue({ ok: true, login: 'SimSan', display_name: 'SimSan' })
  mockedApi.zooniverseProjects.mockResolvedValue({ results: ZOONIVERSE_PROJECTS })
  mockedApi.zooniverseWorkflows.mockResolvedValue({ results: [
    { id: 29186, display_name: 'Doñana National Park', active: true, exportable: true },
    { id: 5, display_name: 'Old test workflow', active: false, exportable: false },
  ] })
  mockedApi.zooniverseWorkflowExport.mockResolvedValue({ export: { state: 'ready', pending: false, updated_at: '2026-09-20T10:00:00Z', file_date: '2026-09-20T10:00:00Z' } })
  mockedApi.trapperGetConfig.mockResolvedValue({ base_url: 'https://trapper.example.org', user_name: 'alice', has_password: true })
  mockedApi.trapperTestConnection.mockResolvedValue({ ok: true, research_projects_count: 1 })
  mockedApi.trapperResearchProjects.mockResolvedValue({ results: RESEARCH_PROJECTS })
  mockedApi.trapperClassificationProjects.mockResolvedValue({ results: CLASSIFICATION_PROJECTS })
  mockedApi.trapperCollections.mockResolvedValue({ results: COLLECTIONS })
  mockedApi.trapperDeployments.mockResolvedValue({ results: DEPLOYMENTS })
})

async function chooseWorkflow() {
  await userEvent.click(await screen.findByRole('button', { name: 'Pick European Camera Trap Project' }))
  await userEvent.click(await screen.findByLabelText('Workflow'))
  await userEvent.click(await screen.findByRole('option', { name: /Doñana National Park \(#29186\)/ }))
}

const cont = (to: RegExp) => userEvent.click(screen.getByRole('button', { name: to }))
const toTrapper = () => cont(/continue to trapper deployments/i)
const toExport = () => cont(/continue to export/i)

async function chooseTrapperImages() {
  await userEvent.type(await screen.findByLabelText('Research project'), 'Doñana')
  await userEvent.click(await screen.findByRole('option', { name: 'DONA — Doñana' }))
  await userEvent.click(await screen.findByRole('button', { name: 'Pick Main CP' }))
  await userEvent.click(await screen.findByRole('button', { name: /Pick R0033/ }))
  await screen.findByText(/\d+ of \d+ deployments selected/)
}

/** From the options to the export itself: the summary, then its button. */
async function startExport() {
  await userEvent.click(screen.getByRole('button', { name: /continue to review/i }))
  await userEvent.click(screen.getByRole('button', { name: /export classifications/i }))
}

/** The three steps, up to the summary with its Export classifications button. */
async function reachSummary() {
  await chooseWorkflow()
  await toTrapper()
  await chooseTrapperImages()
  await toExport()
}

describe('ExportClassificationsPage', () => {
  it("starts with the settings' default project and workflow chosen", async () => {
    render(
      <PreferencesContext.Provider value={preferencesWith({ defaultZooniverseProject: 30567, defaultZooniverseWorkflow: 29186 })}>
        <ExportClassificationsPage onBack={vi.fn()} />
      </PreferencesContext.Provider>,
    )
    expect(await screen.findByRole('button', { name: 'Let go of European Camera Trap Project' })).toHaveAttribute('aria-pressed', 'true')
    await waitFor(() => expect(screen.getByLabelText('Workflow')).toHaveDisplayValue(/Doñana National Park \(#29186\)/))
    expect(await screen.findByRole('radio', { name: /use the available export/i })).toBeChecked()
  })

  it('leaves the workflow to be chosen when the default is not one of the project’s', async () => {
    render(
      <PreferencesContext.Provider value={preferencesWith({ defaultZooniverseProject: 30567, defaultZooniverseWorkflow: 777 })}>
        <ExportClassificationsPage onBack={vi.fn()} />
      </PreferencesContext.Provider>,
    )
    await screen.findByRole('button', { name: 'Let go of European Camera Trap Project' })
    await waitFor(() => expect(mockedApi.zooniverseWorkflows).toHaveBeenCalled())
    expect(screen.getByLabelText('Workflow')).toHaveDisplayValue('')
  })

  it("lists the project's workflows, only those it can vote enabled, and its latest export", async () => {
    render(<ExportClassificationsPage onBack={vi.fn()} />)
    await chooseWorkflow()

    expect(mockedApi.zooniverseWorkflows).toHaveBeenCalledWith({ username: '', password: '' }, 30567)
    expect(await screen.findByRole('radio', { name: /use the available export/i })).toBeChecked()
    expect(screen.getByText(/20 Sep 2026, 10:00 UTC · starts downloading right away/)).toBeInTheDocument()
    expect(screen.getByText(/classifications made after this date are not included/i)).toBeInTheDocument()
    expect(screen.getByText('Available')).toBeInTheDocument()
    expect(screen.getByRole('radio', { name: /generate a new export/i })).not.toBeChecked()
    // Folder, classified by and CSV size come from the settings: nothing to ask here.
    expect(screen.queryByLabelText('Folder')).not.toBeInTheDocument()
    expect(screen.queryByLabelText('Classified by')).not.toBeInTheDocument()
    expect(screen.queryByLabelText('Largest CSV (MB)')).not.toBeInTheDocument()
    // The export itself is the last step.
    expect(screen.queryByRole('button', { name: /export classifications/i })).not.toBeInTheDocument()
  })

  it('doesn’t ask normal mode which export to use: the available one, said in the summary', async () => {
    render(<PreferencesContext.Provider value={preferencesWith({ mode: 'normal' })}><ExportClassificationsPage onBack={vi.fn()} /></PreferencesContext.Provider>)
    await chooseWorkflow()
    await screen.findByText('Checking its classifications export…').catch(() => null)
    await toTrapper()
    await screen.findByText(/Classifications export: the latest, of 20 Sep 2026, 10:00 UTC/)
    expect(screen.queryByRole('radio', { name: /use the available export/i })).not.toBeInTheDocument()
    expect(screen.queryByRole('radio', { name: /generate a new export/i })).not.toBeInTheDocument()
    expect(screen.queryByText('Classification export')).not.toBeInTheDocument()
  })

  it('makes a new export first in normal mode when there is none', async () => {
    mockedApi.zooniverseWorkflowExport.mockResolvedValue({ export: null })
    render(<PreferencesContext.Provider value={preferencesWith({ mode: 'normal' })}><ExportClassificationsPage onBack={vi.fn()} /></PreferencesContext.Provider>)
    await chooseWorkflow()
    await toTrapper()
    expect(await screen.findByText(/Classifications export: none yet — one is made first/)).toBeInTheDocument()
    expect(screen.queryByRole('radio', { name: /generate a new export/i })).not.toBeInTheDocument()
  })

  it('uses the saved connection: no credentials to fill in, and the projects load by themselves', async () => {
    render(<ExportClassificationsPage onBack={vi.fn()} />)
    await chooseWorkflow()

    expect(screen.queryByRole('button', { name: /test connection/i })).not.toBeInTheDocument()
    expect(screen.queryByLabelText('Username')).not.toBeInTheDocument()
    expect(screen.queryByLabelText('Trapper URL')).not.toBeInTheDocument()
    expect(mockedApi.zooniverseProjects).toHaveBeenCalledWith({ username: '', password: '' })
    // Trapper's research projects load once its step is reached.
    expect(mockedApi.trapperResearchProjects).not.toHaveBeenCalled()
    await toTrapper()
    await waitFor(() => expect(mockedApi.trapperResearchProjects).toHaveBeenCalledWith({ url: '', username: '', password: '' }))
  })

  it('says while the projects load, then lists them as labels that can be searched', async () => {
    let resolve: (v: { results: typeof ZOONIVERSE_PROJECTS }) => void = () => {}
    mockedApi.zooniverseProjects.mockReturnValue(new Promise((r) => { resolve = r }))
    render(<ExportClassificationsPage onBack={vi.fn()} />)

    expect(await screen.findByText('Loading your projects…')).toBeInTheDocument()
    await act(async () => resolve({ results: ZOONIVERSE_PROJECTS }))
    await userEvent.type(await screen.findByLabelText('Search Zooniverse projects'), 'iberian')
    expect(screen.getByRole('button', { name: /Pick Iberian Camera Trap Project/ })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /Pick European/ })).not.toBeInTheDocument()
  })

  it('doesn’t let a workflow that can’t be exported be chosen', async () => {
    render(<ExportClassificationsPage onBack={vi.fn()} />)
    await userEvent.click(await screen.findByRole('button', { name: 'Pick European Camera Trap Project' }))
    await userEvent.click(await screen.findByLabelText('Workflow'))
    const old = await screen.findByRole('option', { name: /Old test workflow.*can.t be exported/ })
    expect(old).toHaveAttribute('aria-disabled', 'true')
    await userEvent.click(old)
    expect(mockedApi.zooniverseWorkflowExport).not.toHaveBeenCalled()
  })

  it('goes step by step: Zooniverse, Trapper deployments, then the review and the export', async () => {
    render(<ExportClassificationsPage onBack={vi.fn()} />)
    await screen.findByRole('button', { name: 'Pick European Camera Trap Project' })
    expect(screen.getByRole('heading', { name: 'Zooniverse project' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /continue to trapper deployments/i })).toBeDisabled() // no workflow yet
    expect(screen.getAllByRole('img', { name: 'Locked' })).toHaveLength(3)

    // A tick for each choice: the project, then the workflow.
    expect(screen.queryByRole('img', { name: 'Done' })).not.toBeInTheDocument()
    await userEvent.click(await screen.findByRole('button', { name: 'Pick European Camera Trap Project' }))
    expect(screen.getAllByRole('img', { name: 'Done' })).toHaveLength(1)
    await userEvent.click(await screen.findByLabelText('Workflow'))
    await userEvent.click(await screen.findByRole('option', { name: /Doñana National Park \(#29186\)/ }))
    expect(screen.getAllByRole('img', { name: 'Done' })).toHaveLength(2)
    await toTrapper()
    expect(screen.getByText('Completed')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /continue to export/i })).toBeDisabled() // no images yet

    await chooseTrapperImages()
    await toExport()
    expect(screen.getAllByText('Completed')).toHaveLength(2)
    expect(screen.getAllByText(/European Camera Trap Project/).length).toBeGreaterThan(0)
    expect(screen.getAllByText(/Doñana National Park/).length).toBeGreaterThan(0)
    expect(screen.getByText(/Classifications export: the latest, of 20 Sep 2026, 10:00 UTC/)).toBeInTheDocument()
    expect(screen.getAllByText(/Main CP/).at(-1)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /continue to review/i })).toBeEnabled()
    // The summary comes first, and nothing is done until its button is pressed.
    await userEvent.click(screen.getByRole('button', { name: /continue to review/i }))
    const plan = within(screen.getByRole('table', { name: 'Plan' }))
    expect(plan.getByText('Workflow')).toBeInTheDocument()
    expect(plan.getByText('Doñana National Park (#29186)')).toBeInTheDocument()
    expect(plan.getByText('Import into Trapper')).toBeInTheDocument()
    expect(mockedApi.exportClassifications).not.toHaveBeenCalled()
    expect(screen.getByRole('button', { name: /export classifications/i })).toBeEnabled()

    // A closed step keeps what was chosen.
    await userEvent.click(screen.getByRole('button', { name: 'Edit Trapper deployments' }))
    expect(screen.getByRole('button', { name: /Let go of R0033/ })).toBeInTheDocument()
  })

  it('leaves for the task choice', async () => {
    const onBack = vi.fn()
    render(<ExportClassificationsPage onBack={onBack} />)
    await userEvent.click(screen.getByRole('button', { name: /^back$/i }))
    expect(onBack).toHaveBeenCalledTimes(1)
  })

  it('says when the workflow has no export yet', async () => {
    mockedApi.zooniverseWorkflowExport.mockResolvedValue({ export: null })
    render(<ExportClassificationsPage onBack={vi.fn()} />)
    await chooseWorkflow()
    expect(await screen.findByText(/One will be made first/)).toBeInTheDocument()
    expect(screen.queryByRole('radio', { name: /use the available export/i })).not.toBeInTheDocument()
    expect(screen.getByRole('radio', { name: /generate a new export/i })).toBeChecked()
    expect(screen.getByRole('radio', { name: /generate a new export/i })).toBeDisabled()
  })

  it('uses the file of an export Zooniverse still says is being created, and lets it be asked again', async () => {
    mockedApi.zooniverseWorkflowExport.mockResolvedValue({
      export: { state: 'creating', pending: true, updated_at: '2026-10-02T08:48:00Z', file_date: '2026-10-02T07:57:00Z' },
    })
    render(<ExportClassificationsPage onBack={vi.fn()} />)
    await chooseWorkflow()
    expect(await screen.findByRole('radio', { name: /use the available export/i })).toBeChecked()
    expect(screen.getByText(/never finished — it can be asked again/)).toBeInTheDocument()
    expect(screen.getByRole('radio', { name: /generate a new export/i })).toBeEnabled()
  })

  it('doesn’t let a new export be asked for within 24 hours of the last request', async () => {
    const now = new Date(Date.now() - 2 * 60 * 60 * 1000).toISOString()
    mockedApi.zooniverseWorkflowExport.mockResolvedValue({
      export: { state: 'creating', pending: true, updated_at: now, file_date: '2026-10-02T07:57:00Z' },
    })
    render(<ExportClassificationsPage onBack={vi.fn()} />)
    await chooseWorkflow()
    expect(await screen.findByText(/isn’t done yet — this one is used/)).toBeInTheDocument()
    expect(screen.getByRole('radio', { name: /generate a new export/i })).toBeDisabled()
    expect(screen.getByText(/once every 24 hours.*next request will be available on/)).toBeInTheDocument()
  })

  it('exports the CSV with its progress, then says how to import it into Trapper', async () => {
    const run = controlledExport()
    render(<ExportClassificationsPage onBack={vi.fn()} />)
    await reachSummary()
    await userEvent.click(screen.getByRole('radio', { name: /generate a new export/i }))
    await startExport()

    expect(mockedApi.exportClassifications).toHaveBeenCalledWith(
      { username: '', password: '' }, 29186, expect.objectContaining({ collection: { pk: 33, name: 'R0033' } }),
      { regenerate: true, saveZooAnnotations: true, saveRawExport: false },
      expect.any(Function), expect.any(AbortSignal),
    )

    expect(screen.getByRole('status', { name: 'In progress' })).toBeInTheDocument()
    expect(screen.getByText('In progress')).toBeInTheDocument()
    run.send({ type: 'export', state: 'generating', updated_at: null })
    expect(screen.getByText(/Making a new classifications export/)).toBeInTheDocument()
    run.send({ type: 'export', state: 'ready', updated_at: '2026-09-26T09:00:00Z' })
    run.send({ type: 'classifications', rows: 5000, bytes: 512 * 1024, total_bytes: 1024 * 1024 })
    expect(screen.getByRole('progressbar', { name: 'Rows downloaded' })).toHaveAttribute('aria-valuenow', '50')
    run.send({ type: 'classifications_done', rows: 8, subjects: 5 })
    run.send({ type: 'trapper', total: 2 })
    run.send({ type: 'deployment', deployment_id: 'R0033-DONA_0001_A', media: 3, observations: 4 })
    expect(screen.getByText('1 of 2 · 4 observations')).toBeInTheDocument()
    run.send({ type: 'subjects', total: 5 })
    run.send({ type: 'progress', done: 5 })
    run.send({ type: 'done', ...RESULT })
    await run.finish()

    expect(screen.getByText('Export completed')).toBeInTheDocument()
    expect(screen.getByText(/3 observations ready to import into Trapper/)).toBeInTheDocument()
    expect(screen.queryByRole('status', { name: 'In progress' })).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Edit Review and export' })).toBeInTheDocument()
    expect(screen.getByText('Images classified')).toBeInTheDocument()
    expect(screen.getByText('Subjects exported')).toBeInTheDocument()
    expect(screen.getByText(/Not in the Trapper selection/)).toBeInTheDocument()
    // The technical side is folded away, in Details.
    expect(screen.queryByText(/plus the volunteers/)).not.toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: /^details$/i }))
    expect(screen.queryByText(/observations_wf29186_cp10_col33_20260926-100000\.csv/)).not.toBeInTheDocument()
    expect(screen.getByText(/3 rows · 900 KB.*plus the volunteers’ answers|3 rows · 1 KB.*plus the volunteers’ answers/)).toBeInTheDocument()
    mockedApi.openExportFolder.mockResolvedValue({ ok: true, path: '/exports' })
    expect(screen.getByText('/exports/wf29186_cp10_col33_20260926-100000')).toBeInTheDocument()
    expect(screen.getByText(/and the original Zooniverse data \(5\.0 MB\)/)).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: /open folder/i }))
    // This export's own folder, not the export folder.
    expect(mockedApi.openExportFolder).toHaveBeenCalledWith('/exports/wf29186_cp10_col33_20260926-100000')
    // Imported into Trapper only when asked.
    expect(screen.getByRole('button', { name: 'Import into Trapper' })).toBeInTheDocument()
    expect(mockedApi.importToTrapper).not.toHaveBeenCalled()
  })

  it('ends with the result and its buttons: another retrieval, or the menu', async () => {
    const run = controlledExport()
    const onBack = vi.fn()
    render(<ExportClassificationsPage onBack={onBack} />)
    await reachSummary()
    await startExport()
    expect(screen.queryByRole('button', { name: /export classifications/i })).not.toBeInTheDocument() // the summary gives way to the progress
    run.send({ type: 'done', ...RESULT })
    await run.finish()
    await userEvent.click(await screen.findByRole('button', { name: 'Back to the menu' }))
    expect(onBack).toHaveBeenCalled()
    await userEvent.click(screen.getByRole('button', { name: 'Retrieve other classifications' }))
    expect(await screen.findByRole('button', { name: 'Pick European Camera Trap Project' })).toBeInTheDocument() // from the start
    expect(screen.queryByText('Back to the menu')).not.toBeInTheDocument()
  })

  it('keeps the original Zooniverse data only when asked to', async () => {
    controlledExport()
    render(<ExportClassificationsPage onBack={vi.fn()} />)
    await reachSummary()
    expect(screen.getByRole('checkbox', { name: /keep the original zooniverse data/i })).not.toBeChecked()
    await userEvent.click(screen.getByRole('checkbox', { name: /keep the original zooniverse data/i }))
    await startExport()

    expect(mockedApi.exportClassifications).toHaveBeenCalledWith(
      expect.anything(), 29186, expect.anything(),
      { regenerate: false, saveZooAnnotations: true, saveRawExport: true },
      expect.any(Function), expect.any(AbortSignal),
    )
  })

  it('in normal mode there is no Options step: Trapper goes straight to the review, and the result goes into Trapper', async () => {
    const run = controlledExport()
    mockedApi.importToTrapper.mockResolvedValue()
    render(<PreferencesContext.Provider value={preferencesWith({ mode: 'normal' })}><ExportClassificationsPage onBack={vi.fn()} /></PreferencesContext.Provider>)
    // three steps, not four
    expect(screen.queryByText('Options')).not.toBeInTheDocument()
    await chooseWorkflow()
    await toTrapper()
    // in normal mode the collection is the last thing chosen: its deployments all go
    await userEvent.type(await screen.findByLabelText('Research project'), 'Doñana')
    await userEvent.click(await screen.findByRole('option', { name: 'DONA — Doñana' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Pick Main CP' }))
    await userEvent.click(await screen.findByRole('button', { name: /Pick R0033/ }))
    await waitFor(() => expect(screen.getByRole('button', { name: /continue to review/i })).toBeEnabled())
    expect(screen.queryByRole('button', { name: /continue to export/i })).not.toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: /continue to review/i }))
    expect(screen.queryByRole('checkbox')).not.toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Review and export' })).toBeInTheDocument()
    // back goes to the Trapper step, not to a step that is not there
    await userEvent.click(screen.getAllByRole('button', { name: /back/i }).at(-1)!) // the review's, the last one
    expect(screen.getByRole('button', { name: /continue to review/i })).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: /continue to review/i }))
    await userEvent.click(screen.getByRole('button', { name: /export classifications/i }))
    expect(mockedApi.exportClassifications).toHaveBeenCalledWith(
      expect.anything(), 29186, expect.anything(),
      { regenerate: false, saveZooAnnotations: false, saveRawExport: false },
      expect.any(Function), expect.any(AbortSignal),
    )
    run.send({ type: 'done', ...RESULT })
    await run.finish()
    await waitFor(() => expect(mockedApi.importToTrapper).toHaveBeenCalled())
  })

  it('in expert mode the extra files are optional, apart from the import', async () => {
    controlledExport()
    render(<ExportClassificationsPage onBack={vi.fn()} />)
    await reachSummary()
    expect(screen.getByRole('group', { name: /extra files/i })).toBeInTheDocument()
    expect(screen.getByRole('checkbox', { name: /import into trapper when finished/i })).not.toBeChecked()
  })

  it('imports into Trapper right away when asked to', async () => {
    const run = controlledExport()
    mockedApi.importToTrapper.mockResolvedValue()
    render(<ExportClassificationsPage onBack={vi.fn()} />)
    await reachSummary()
    await userEvent.click(screen.getByRole('checkbox', { name: /import into trapper when finished/i }))
    await startExport()
    run.send({ type: 'done', ...RESULT })
    await run.finish()

    await waitFor(() => expect(mockedApi.importToTrapper).toHaveBeenCalledWith(
      'https://trapper.example.org', 10, [RESULT.files[0].path], false, expect.any(Function), expect.any(AbortSignal),
    ))
  })

  it('shows why it failed', async () => {
    mockedApi.exportClassifications.mockRejectedValue(new Error('Collection 33 is not in classification project 10.'))
    render(<ExportClassificationsPage onBack={vi.fn()} />)
    await reachSummary()
    await startExport()
    expect((await screen.findAllByText(/is not in classification project/)).length).toBeGreaterThan(0)
    expect(screen.getByText('The export was interrupted')).toBeInTheDocument()
    expect(screen.getByText('Error')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Retry' })).toBeEnabled()
    expect(screen.getByText(/Nothing was written/)).toBeInTheDocument()
  })
})
