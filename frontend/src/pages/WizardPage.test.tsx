// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import type { ReactElement } from 'react'
import { api } from '../api'
import { PreferencesContext, preferencesWith } from '../lib/preferences'
import WizardPage from './WizardPage'
import {
  APP_SETTINGS, CLASSIFICATION_PROJECTS, COLLECTIONS, DEPLOYMENTS, DESTINATION, DESTINATION_SESSION, FILTERED_SESSION, RESEARCH_PROJECTS,
  SESSION, SUBJECT_SETS, ZOONIVERSE_PROJECTS,
} from '../test/fixtures'

vi.mock('../api', () => ({
  api: {
    trapperGetConfig: vi.fn(),
    trapperTestConnection: vi.fn(),
    trapperResearchProjects: vi.fn(),
    trapperClassificationProjects: vi.fn(),
    trapperCollections: vi.fn(),
    trapperDeployments: vi.fn(),
    saveSelection: vi.fn(),
    saveCriteria: vi.fn(),
    saveDestination: vi.fn(),
    zooniverseGetConfig: vi.fn(),
    zooniverseTestConnection: vi.fn(),
    zooniverseProjects: vi.fn(),
    zooniverseSubjectSets: vi.fn(),
    trapperUploadPreview: vi.fn(),
    getSettings: vi.fn(),
  },
}))

const mockedApi = vi.mocked(api)

beforeEach(() => {
  vi.clearAllMocks()
  mockedApi.trapperGetConfig.mockResolvedValue({ base_url: 'https://trapper.example.org', user_name: 'alice', has_password: true })
  mockedApi.trapperTestConnection.mockResolvedValue({ ok: true, research_projects_count: 1 })
  mockedApi.trapperResearchProjects.mockResolvedValue({ results: RESEARCH_PROJECTS })
  mockedApi.trapperClassificationProjects.mockResolvedValue({ results: CLASSIFICATION_PROJECTS })
  mockedApi.trapperCollections.mockResolvedValue({ results: COLLECTIONS })
  mockedApi.trapperDeployments.mockResolvedValue({ results: DEPLOYMENTS })
  mockedApi.saveSelection.mockImplementation(async (selection, taskId) => ({ ...SESSION, task_id: taskId ?? 'new-task', selection }))
  mockedApi.saveCriteria.mockImplementation(async (taskId, criteria) => ({ ...SESSION, task_id: taskId, phase: 'filtered', criteria }))
  mockedApi.saveDestination.mockImplementation(async (taskId, destination) => (
    { ...FILTERED_SESSION, task_id: taskId, phase: 'destination', destination }
  ))
  mockedApi.zooniverseGetConfig.mockResolvedValue({ user_name: 'SimSan', has_password: true })
  mockedApi.zooniverseTestConnection.mockResolvedValue({ ok: true, login: 'SimSan', display_name: 'SimSan' })
  mockedApi.zooniverseProjects.mockResolvedValue({ results: ZOONIVERSE_PROJECTS })
  mockedApi.zooniverseGetConfig.mockResolvedValue({ user_name: 'wildintel', has_password: true })
  mockedApi.zooniverseSubjectSets.mockResolvedValue({ results: SUBJECT_SETS })
  mockedApi.getSettings.mockResolvedValue(APP_SETTINGS)
})

async function reachImagesStep() {
  await userEvent.click(screen.getByRole('button', { name: /upload images to zooniverse/i }))
  await userEvent.click(screen.getByRole('button', { name: /trapper instance/i }))
  // No connection step: the saved account's research projects load by themselves.
  await waitFor(() => expect(screen.getByLabelText('Research project')).toBeEnabled())
  expect(screen.queryByLabelText('Trapper URL')).not.toBeInTheDocument()
}

async function chooseImages() {
  await userEvent.type(await screen.findByLabelText('Research project'), 'Doñana')
  await userEvent.click(await screen.findByRole('option', { name: 'DONA — Doñana' }))
  await userEvent.click(await screen.findByRole('button', { name: 'Pick Main CP' }))
  await userEvent.click(await screen.findByRole('button', { name: /Pick R0033/ }))
  await screen.findByText(/\d+ of \d+ deployments selected/)
}

describe('WizardPage', () => {
  it('offers both tasks', () => {
    render(<WizardPage />)
    expect(screen.getByRole('button', { name: /upload images to zooniverse/i })).toBeEnabled()
    expect(screen.getByRole('button', { name: /retrieve classifications/i })).toBeEnabled()
  })

  it('has a Quick guide at the right of the title, with the work from end to end — shut with its cross or Escape', async () => {
    render(<WizardPage />)
    const button = screen.getByRole('button', { name: 'Quick guide' })
    expect(screen.queryByRole('dialog', { name: 'Quick guide' })).not.toBeInTheDocument()

    await userEvent.click(button)
    const panel = within(screen.getByRole('dialog', { name: 'Quick guide' }))
    expect(panel.getAllByRole('heading', { level: 3 }).map((h) => h.textContent))
      .toEqual(['Set up your accounts', 'Upload images to Zooniverse', 'Retrieve classifications'])

    await userEvent.click(panel.getByRole('button', { name: 'Close the quick guide' }))
    expect(screen.queryByRole('dialog', { name: 'Quick guide' })).not.toBeInTheDocument()
    await userEvent.click(button)
    await userEvent.keyboard('{Escape}')
    expect(screen.queryByRole('dialog', { name: 'Quick guide' })).not.toBeInTheDocument()
  })

  it('numbers the tasks in the order of the work, with the utilities apart', () => {
    render(<WizardPage />)
    const cards = screen.getAllByTestId('task-step').map((step) => step.closest('button'))
    expect(cards.map((card) => card?.querySelector('strong')?.textContent)).toEqual(['Upload images to Zooniverse', 'Retrieve classifications'])
    expect(screen.getAllByTestId('task-step').map((step) => step.textContent)).toEqual(['1', '2'])
    expect(screen.getByRole('button', { name: /open utilities/i }).querySelector('[data-testid="task-step"]')).toBeNull()
  })

  it('the source step says its title under the progress bar, with cards with line icons and a Back with its arrow', async () => {
    render(<WizardPage />)
    await userEvent.click(screen.getByRole('button', { name: /upload images to zooniverse/i }))
    expect(screen.getByRole('heading', { level: 2, name: 'Where are the images?' })).toBeInTheDocument()
    expect(screen.getByText('Choose where the images to upload come from.')).toBeInTheDocument()
    for (const name of [/trapper instance/i, /camtrap dp package/i]) {
      const card = screen.getByRole('button', { name })
      expect(card.querySelector('svg')).not.toBeNull()
      expect(card).not.toHaveTextContent(/[🌐📦]/u)
    }
    expect(screen.getByRole('button', { name: /^back$/i }).querySelector('svg')).not.toBeNull()
    await userEvent.click(screen.getByRole('button', { name: /camtrap dp package/i }))
    expect(screen.getByRole('heading', { level: 2, name: 'Choose the images' })).toBeInTheDocument()
  })

  it('retrieving classifications opens its own page, and comes back', async () => {
      render(<WizardPage />)
    await userEvent.click(screen.getByRole('button', { name: /retrieve classifications/i }))
    expect(screen.getByRole('heading', { name: 'Zooniverse project' })).toBeInTheDocument()
    expect(screen.getByText('What do you want to do?').closest('.hidden')).not.toBeNull()

    await userEvent.click(screen.getByRole('button', { name: /^back$/i }))
    expect(screen.queryByRole('heading', { name: 'Zooniverse project' })).not.toBeInTheDocument()
    expect(screen.getByText('What do you want to do?').closest('.hidden')).toBeNull()
  })

  it('says when it has something under way, and shows no step indicator on the task choice', async () => {
    const onProgressChange = vi.fn()
    render(<WizardPage onProgressChange={onProgressChange} />)
    expect(onProgressChange).toHaveBeenLastCalledWith(false)
    expect(screen.queryByText('Filters')).not.toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: /upload images to zooniverse/i }))
    expect(onProgressChange).toHaveBeenLastCalledWith(true)
    // The indicator starts at Source — the task choice isn't one of its steps.
    expect(screen.getByText('Source')).toBeInTheDocument()
    expect(screen.queryByText('Task')).not.toBeInTheDocument()
  })

  it('opens the utilities from the first step, and comes back', async () => {
    render(<WizardPage />)
    await userEvent.click(screen.getByRole('button', { name: /utils/i }))

    expect(screen.getByRole('heading', { name: 'Utilities' })).toBeInTheDocument()
    // Hidden, not unmounted — the wizard keeps its state.
    expect(screen.getByText('What do you want to do?').closest('.hidden')).not.toBeNull()
    for (const name of [/Update metadata/, /Download subject sets/, /Validation & audit/]) {
      expect(screen.getByRole('button', { name })).toBeEnabled()
    }

    await userEvent.click(screen.getByRole('button', { name: /^back$/i }))
    expect(screen.queryByRole('heading', { name: 'Utilities' })).not.toBeInTheDocument()
    expect(screen.getByText('What do you want to do?').closest('.hidden')).toBeNull()
  })

  it('offers Trapper and Camtrap DP as the sources', async () => {
    render(<WizardPage />)
    await userEvent.click(screen.getByRole('button', { name: /upload images to zooniverse/i }))
    expect(screen.getByRole('button', { name: /trapper instance/i })).toBeEnabled()
    expect(screen.getByRole('button', { name: /camtrap dp package/i })).toBeEnabled()
    expect(screen.queryByText(/local files/i)).not.toBeInTheDocument()
  })

  it('saves the chosen images into a session and shows them on the filters step', async () => {
    render(<WizardPage />)
    await reachImagesStep()
    expect(screen.getByRole('button', { name: /^next/i })).toBeDisabled()

    await chooseImages()
    await userEvent.click(screen.getByRole('button', { name: /^next/i }))

    expect(mockedApi.saveSelection).toHaveBeenCalledWith(expect.objectContaining({ all_deployments: true }), undefined)
    expect(await screen.findByText('Choose which images to upload')).toBeInTheDocument()
    expect(screen.getByText(/^All 2 · 350 images/)).toBeInTheDocument()
    expect(screen.getByLabelText(/max\. gap within a sequence/i)).toHaveValue('90')
  })

  it("starts a new run's criteria from the settings page's own", async () => {
    mockedApi.getSettings.mockResolvedValue({
      ...APP_SETTINGS, SEQUENCES: { ...APP_SETTINGS.SEQUENCES, max_interval: 300, remove_middle_vehicles: true },
    })
    render(<WizardPage resumeSession={SESSION} />)
    expect(await screen.findByLabelText(/max\. gap within a sequence/i)).toHaveValue('300')
    expect(screen.getByRole('checkbox', { name: /remove vehicles/i })).toBeChecked()
  })

  it("keeps a resumed run's own criteria over the settings page's", async () => {
    mockedApi.getSettings.mockResolvedValue({ ...APP_SETTINGS, SEQUENCES: { ...APP_SETTINGS.SEQUENCES, max_interval: 300 } })
    render(<WizardPage resumeSession={{ ...FILTERED_SESSION, phase: 'selected' }} />)
    expect(await screen.findByLabelText(/max\. gap within a sequence/i)).toHaveValue('120')
  })

  it('saves the criteria into the session and goes on to the Zooniverse step', async () => {
    render(<WizardPage resumeSession={SESSION} />)
    await userEvent.clear(await screen.findByLabelText(/images per sequence/i))
    await userEvent.type(screen.getByLabelText(/images per sequence/i), '3')
    await userEvent.click(screen.getByRole('checkbox', { name: /remove vehicles/i }))
    await userEvent.click(screen.getByRole('button', { name: /^next: zooniverse setup/i }))

    expect(mockedApi.saveCriteria).toHaveBeenCalledWith('task-1', {
      max_interval: 90, images_per_sequence: 3, only_classified: false, remove_middle_humans: true, remove_middle_vehicles: true,
      collapse_empty_sequences: false,
    })
    expect(await screen.findByText('Where to upload them')).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: /^back$/i }))
    expect(screen.getByLabelText(/images per sequence/i)).toHaveValue('3')
  })

  it('saves the Zooniverse destination and shows everything on the upload step', async () => {
    render(<WizardPage resumeSession={FILTERED_SESSION} />)
    expect(screen.getByRole('button', { name: /^next/i })).toBeDisabled()
    await userEvent.click(await screen.findByRole('button', { name: 'Pick European Camera Trap Project' }))
    await userEvent.clear(screen.getByLabelText('Subject set name'))
    await userEvent.type(screen.getByLabelText('Subject set name'), DESTINATION.subject_set_name)
    await userEvent.click(screen.getByRole('button', { name: /^next/i }))

    expect(mockedApi.saveDestination).toHaveBeenCalledWith('task-1', DESTINATION)
    expect(await screen.findByRole('heading', { name: 'Review and upload' })).toBeInTheDocument()
    expect(screen.getByRole('region', { name: 'What is going to be done' })).toBeInTheDocument()
    expect(screen.getByText('Nothing is sent until you confirm')).toBeInTheDocument()
    // the groups of the plan come closed, each in a line
    const plan = within(screen.getByRole('region', { name: 'What is going to be done' }))
    expect(plan.getByText(/A gap over 120 s starts a new sequence/)).toBeInTheDocument()
    expect(plan.getByText(`European Camera Trap Project → ${DESTINATION.subject_set_name}`)).toBeInTheDocument()
    expect(plan.queryByRole('table')).not.toBeInTheDocument()
    await userEvent.click(plan.getByRole('button', { name: /Zooniverse/ }))
    expect(plan.getByRole('table', { name: 'Zooniverse' })).toHaveTextContent(DESTINATION.subject_set_name)
    await userEvent.click(plan.getByRole('button', { name: /Sequences/ }))
    expect(plan.getByText(/Gap over 120 s/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /^dry run$/i })).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: /^back$/i }))
    expect(screen.getByRole('button', { name: 'Let go of European Camera Trap Project' })).toBeInTheDocument()
    expect(screen.getByLabelText('Subject set name')).toHaveValue(DESTINATION.subject_set_name)
  })

  it('does not go on while a criterion is invalid', async () => {
    render(<WizardPage resumeSession={SESSION} />)
    await userEvent.clear(await screen.findByLabelText(/max\. gap within a sequence/i))
    expect(screen.getByRole('button', { name: /^next/i })).toBeDisabled()
    expect(screen.getByText(/whole numbers of at least 1/)).toBeInTheDocument()
  })

  it('keeps the Trapper choices when going Back, and updates the same session', async () => {
    render(<WizardPage />)
    await reachImagesStep()
    await chooseImages()
    await userEvent.click(screen.getByRole('button', { name: /^next/i }))
    await screen.findByText('Choose which images to upload')

    await userEvent.click(screen.getByRole('button', { name: /^back$/i }))
    expect(screen.getByRole('button', { name: /Let go of R0033/ })).toBeInTheDocument()
    await userEvent.click(screen.getByRole('checkbox', { name: 'R0033-DONA_0007_B' }))
    await userEvent.click(screen.getByRole('button', { name: /^next/i }))

    await waitFor(() => expect(mockedApi.saveSelection).toHaveBeenCalledTimes(2))
    expect(mockedApi.saveSelection).toHaveBeenLastCalledWith(expect.objectContaining({ all_deployments: false }), 'new-task')
    expect(await screen.findByText(/^1 selected/)).toBeInTheDocument()
    // (the Images step stays mounted behind, with the same count in its bar)
    expect(screen.getAllByText(/· 150 images/).at(-1)).toBeInTheDocument()
  })

  it('tells what was chosen under the steps bar, with the details a press away', async () => {
    render(<WizardPage resumeSession={SESSION} />)
    const bar = within(await screen.findByRole('region', { name: 'What you chose' }))
    // only the last choices, with the rest in the details
    expect(bar.getByText('R0033')).toBeInTheDocument()
    expect(bar.queryByText('https://trapper.example.org')).not.toBeInTheDocument()
    expect(bar.queryByText('Doñana')).not.toBeInTheDocument()
    expect(bar.getByText(/^All 2/)).toBeInTheDocument()
    expect(bar.queryByRole('table')).not.toBeInTheDocument()
    await userEvent.click(bar.getByRole('button', { name: /details/i }))
    expect(bar.getByRole('table')).toBeInTheDocument()
    expect(bar.getByText('https://trapper.example.org')).toBeInTheDocument()
  })

  it('resumes a session with only its images chosen on the filters step', () => {
    render(<WizardPage resumeSession={SESSION} />)
    expect(screen.getByText('Choose which images to upload')).toBeInTheDocument()
    expect(screen.getByText('R0033')).toBeInTheDocument()
  })

  it('resumes a session with its criteria set on the Zooniverse step', () => {
    render(<WizardPage resumeSession={FILTERED_SESSION} />)
    expect(screen.getByText('Where to upload them')).toBeInTheDocument()
  })

  it('resumes a session with its destination set on the upload step, and can go back to it', async () => {
    render(<WizardPage resumeSession={DESTINATION_SESSION} />)
    expect(screen.getByRole('heading', { name: 'Review and upload' })).toBeInTheDocument()
    expect(screen.getByText(new RegExp(`→ ${DESTINATION.subject_set_name}`))).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: /^back$/i }))
    expect(screen.getByText('Where to upload them')).toBeInTheDocument()
    // The saved project is chosen again once the projects load.
    await waitFor(() => expect(screen.getByRole('button', { name: 'Let go of European Camera Trap Project' })).toBeInTheDocument())
    expect(screen.getByLabelText('Subject set name')).toHaveValue(DESTINATION.subject_set_name)
  })

  it('starts over from the first step', async () => {
    render(<WizardPage resumeSession={DESTINATION_SESSION} />)
    await userEvent.click(screen.getByRole('button', { name: /start over/i }))
    expect(screen.getByText('What do you want to do?')).toBeInTheDocument()
  })

  describe('in normal mode', () => {
    const normal = (ui: ReactElement) => render(<PreferencesContext.Provider value={preferencesWith({ mode: 'normal' })}>{ui}</PreferencesContext.Provider>)

    it('has no Filters step: the images go straight to the Zooniverse step, with the default criteria', async () => {
      normal(<WizardPage />)
      await reachImagesStep()
      expect(within(screen.getByRole('list', { name: 'Steps' })).getAllByRole('listitem').map((l) => l.textContent))
        .toEqual(['01Source›', '02Images›', '03Zooniverse›', '04Review and upload'])

      await userEvent.type(await screen.findByLabelText('Research project'), 'Doñana')
      await userEvent.click(await screen.findByRole('option', { name: 'DONA — Doñana' }))
      await userEvent.click(await screen.findByRole('button', { name: 'Pick Main CP' }))
      await userEvent.click(await screen.findByRole('button', { name: /Pick R0033/ }))
      // every deployment is used: there is nothing to choose
      await waitFor(() => expect(screen.getByRole('button', { name: /^next/i })).toBeEnabled())
      expect(screen.queryByText(/deployments selected/)).not.toBeInTheDocument()
      await userEvent.click(screen.getByRole('button', { name: /^next/i }))

      expect(await screen.findByText('Where to upload them')).toBeInTheDocument()
      expect(mockedApi.saveCriteria).toHaveBeenCalledWith('new-task', APP_SETTINGS.SEQUENCES)
      expect(screen.queryByText('Choose which images to upload')).not.toBeInTheDocument()

      await userEvent.click(screen.getByRole('button', { name: /^back$/i }))
      expect(screen.getByText('Choose the images')).toBeVisible()
    })

    it('resumes a session at the Filters step on the Zooniverse step, with the default criteria', async () => {
      normal(<WizardPage resumeSession={SESSION} />)
      expect(await screen.findByText('Where to upload them')).toBeInTheDocument()
      expect(mockedApi.saveCriteria).toHaveBeenCalledWith(SESSION.task_id, APP_SETTINGS.SEQUENCES)
    })
  })
})
