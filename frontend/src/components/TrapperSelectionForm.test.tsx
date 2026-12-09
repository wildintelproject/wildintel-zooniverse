// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { PreferencesContext, preferencesWith } from '../lib/preferences'
import { api } from '../api'
import TrapperSelectionForm from './TrapperSelectionForm'
import { CLASSIFICATION_PROJECTS, COLLECTIONS, DEPLOYMENTS, RESEARCH_PROJECTS } from '../test/fixtures'

vi.mock('../api', () => ({
  api: {
    trapperGetConfig: vi.fn(),
    trapperTestConnection: vi.fn(),
    trapperResearchProjects: vi.fn(),
    trapperClassificationProjects: vi.fn(),
    trapperCollections: vi.fn(),
    trapperDeployments: vi.fn(),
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
})

/** Types into a Combobox to filter it, then clicks the matching option. */
async function chooseCombo(label: string, query: string, optionName: string) {
  const input = await screen.findByLabelText(label)
  await userEvent.type(input, query)
  await userEvent.click(await screen.findByRole('option', { name: optionName }))
}

async function walkToDeployments() {
  await waitFor(() => expect(screen.getByLabelText('Trapper URL')).toHaveValue('https://trapper.example.org'))
  await userEvent.click(screen.getByRole('button', { name: /test connection/i }))
  await chooseCombo('Research project', 'Doñana', 'DONA — Doñana')
  await userEvent.click(await screen.findByRole('button', { name: 'Pick Main CP' }))
  await userEvent.click(await screen.findByRole('button', { name: /Pick R0033/ }))
  await screen.findByText(/\d+ of \d+ deployments selected/)
}

describe('TrapperSelectionForm', () => {
  it('walks research project -> classification project -> collection -> deployments, all chosen by default', async () => {
    const onSelectionChange = vi.fn()
    render(<TrapperSelectionForm onSelectionChange={onSelectionChange} />)
    await walkToDeployments()

    // a blank password reuses the saved one
    expect(mockedApi.trapperTestConnection).toHaveBeenCalledWith({ url: 'https://trapper.example.org', username: 'alice', password: '' })
    // by the collection's own pk — only deployments with images in it come back
    expect(mockedApi.trapperDeployments).toHaveBeenCalledWith(expect.anything(), 2, 33)
    expect(screen.getByText(/70 \/ 100 approved/)).toBeInTheDocument()
    expect(screen.getByText('2 of 2 deployments selected')).toBeInTheDocument()
    expect(screen.getByText(/350 images/)).toBeInTheDocument()
    expect(screen.getByText('200')).toBeInTheDocument()
    expect(screen.getByText('2024-09-05 → 2024-11-05')).toBeInTheDocument()
    expect(onSelectionChange).toHaveBeenLastCalledWith(expect.objectContaining({
      research_project: { pk: 2, name: 'Doñana' },
      classification_project: { pk: 10, name: 'Main CP' },
      collection: { pk: 33, name: 'R0033' },
      all_deployments: true,
    }))
  })

  it('heads each part as a numbered one, with what it is for', async () => {
    render(<TrapperSelectionForm onSelectionChange={vi.fn()} />)
    await waitFor(() => expect(screen.getByLabelText('Trapper URL')).toHaveValue('https://trapper.example.org'))
    await userEvent.click(screen.getByRole('button', { name: /test connection/i }))
    await chooseCombo('Research project', 'Doñana', 'DONA — Doñana')
    const head = await screen.findByRole('heading', { name: 'Classification project' })
    const circle = () => head.parentElement?.previousElementSibling
    expect(circle()).toHaveTextContent('3') // after the connection and the research project
    expect(head.nextElementSibling).toHaveTextContent(/DONA.*in which the images were classified/)
  })

  it('closes a part into its summary once the next one is open, and opens it again to edit', async () => {
    render(<TrapperSelectionForm onSelectionChange={vi.fn()} />)
    await walkToDeployments()
    // the classification project and the collection are chosen: each says what was chosen, with a pencil
    const cp = screen.getByRole('heading', { name: 'Classification project' })
    expect(cp.nextElementSibling).toHaveTextContent('Main CP')
    expect(cp.parentElement?.previousElementSibling?.querySelector('svg[aria-label="Done"]')).not.toBeNull()
    expect(screen.getByRole('heading', { name: 'Collection' }).nextElementSibling).toHaveTextContent('R0033')
    expect(screen.getByRole('heading', { name: 'Deployments' })).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: 'Edit Classification project' }))
    expect(cp.nextElementSibling).toHaveTextContent(/in which the images were classified/)
    expect(screen.queryByRole('button', { name: 'Edit Classification project' })).not.toBeInTheDocument()
  })

  it('lets the user choose only some deployments, and none is not a valid selection', async () => {
    const onSelectionChange = vi.fn()
    render(<TrapperSelectionForm onSelectionChange={onSelectionChange} />)
    await walkToDeployments()

    await userEvent.click(screen.getByRole('checkbox', { name: 'R0033-DONA_0007_B' }))
    expect(onSelectionChange).toHaveBeenLastCalledWith(expect.objectContaining({
      deployments: [{ pk: 4, deployment_id: 'R0033-DONA_0001_A', image_count: 150 }], all_deployments: false,
    }))

    expect(screen.getByText('1 of 2 deployments selected')).toBeInTheDocument()
    expect(screen.getByText(/150 images/)).toBeInTheDocument()
    await userEvent.click(screen.getByRole('checkbox', { name: /select all/i })) // back to all
    expect(screen.getByText('2 of 2 deployments selected')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('checkbox', { name: /select none/i })) // none
    expect(onSelectionChange).toHaveBeenLastCalledWith(null)
    expect(screen.getByText(/choose at least one deployment/i)).toBeInTheDocument()
  })

  it('clears everything below when an upper level changes', async () => {
    const onSelectionChange = vi.fn()
    render(<TrapperSelectionForm onSelectionChange={onSelectionChange} />)
    await walkToDeployments()

    await userEvent.click(screen.getByRole('button', { name: 'Let go of Main CP' }))
    expect(screen.queryByLabelText('Collection')).not.toBeInTheDocument()
    expect(screen.queryByText('R0033-DONA_0001_A')).not.toBeInTheDocument()
    expect(onSelectionChange).toHaveBeenLastCalledWith(null)
  })

  it('filters a long list of deployments', async () => {
    mockedApi.trapperDeployments.mockResolvedValue({
      results: Array.from({ length: 12 }, (_, i) => ({ pk: i, deployment_id: `R0033-SITE_${String(i).padStart(2, '0')}`, image_count: 10 })),
    })
    render(<TrapperSelectionForm onSelectionChange={vi.fn()} />)
    await waitFor(() => expect(screen.getByLabelText('Trapper URL')).toHaveValue('https://trapper.example.org'))
    await userEvent.click(screen.getByRole('button', { name: /test connection/i }))
    await chooseCombo('Research project', 'Doñana', 'DONA — Doñana')
    await userEvent.click(await screen.findByRole('button', { name: 'Pick Main CP' }))
    await userEvent.click(await screen.findByRole('button', { name: /Pick R0033/ }))

    await userEvent.type(await screen.findByLabelText('Filter deployments'), 'SITE_1')
    expect(screen.getByText('R0033-SITE_10')).toBeInTheDocument()
    expect(screen.queryByText('R0033-SITE_02')).not.toBeInTheDocument()
  })

  it('shows a connection error', async () => {
    mockedApi.trapperTestConnection.mockRejectedValue(new Error('Incorrect Trapper username or password.'))
    render(<TrapperSelectionForm onSelectionChange={vi.fn()} />)
    await waitFor(() => expect(screen.getByLabelText('Trapper URL')).toHaveValue('https://trapper.example.org'))
    await userEvent.click(screen.getByRole('button', { name: /test connection/i }))

    expect(await screen.findByText('Incorrect Trapper username or password.')).toBeInTheDocument()
    expect(screen.queryByLabelText('Research project')).not.toBeInTheDocument()
  })

  it('chooses the default research project by itself, and loads what is below it', async () => {
    const prefs = preferencesWith({ trapperConfigured: true, defaultResearchProject: 2 })
    render(
      <PreferencesContext.Provider value={prefs}>
        <TrapperSelectionForm onSelectionChange={vi.fn()} useSavedConnection />
      </PreferencesContext.Provider>,
    )
    await waitFor(() => expect(mockedApi.trapperClassificationProjects).toHaveBeenCalledWith({ url: '', username: '', password: '' }, 2))
  })

  it('does not ask for the research project when the selector at the top has it, in either mode, and follows it when it changes', async () => {
    const view = (defaultResearchProject: number | null) => (
      <PreferencesContext.Provider value={preferencesWith({ trapperConfigured: true, defaultResearchProject })}>
        <TrapperSelectionForm onSelectionChange={vi.fn()} useSavedConnection />
      </PreferencesContext.Provider>
    )
    const { rerender } = render(view(2))
    await waitFor(() => expect(mockedApi.trapperClassificationProjects).toHaveBeenCalledWith(expect.anything(), 2))
    expect(screen.queryByLabelText('Research project')).not.toBeInTheDocument()
    expect(await screen.findByRole('region', { name: 'Classification projects table' })).toBeInTheDocument()

    rerender(view(5))   // another one chosen at the top: the form follows it
    await waitFor(() => expect(mockedApi.trapperClassificationProjects).toHaveBeenCalledTimes(1))
    expect(screen.queryByLabelText('Research project')).not.toBeInTheDocument()
  })

  it('says where to choose the research project when there is no default', async () => {
    render(
      <PreferencesContext.Provider value={preferencesWith({ trapperConfigured: true, defaultResearchProject: null })}>
        <TrapperSelectionForm onSelectionChange={vi.fn()} useSavedConnection />
      </PreferencesContext.Provider>,
    )
    expect(await screen.findByText(/choose the research project with the selector at the top/i)).toBeInTheDocument()
    expect(screen.queryByLabelText('Research project')).not.toBeInTheDocument()
  })

  it('asks for it itself when there is no selector at the top (no Trapper account saved)', async () => {
    render(
      <PreferencesContext.Provider value={preferencesWith({ trapperConfigured: false })}>
        <TrapperSelectionForm onSelectionChange={vi.fn()} useSavedConnection />
      </PreferencesContext.Provider>,
    )
    expect(await screen.findByLabelText('Research project')).toBeInTheDocument()
  })
})
