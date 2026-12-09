// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { api } from '../api'
import { PreferencesContext, preferencesWith } from '../lib/preferences'
import ResearchProjectSelect from './ResearchProjectSelect'

vi.mock('../api', () => ({ api: { trapperResearchProjects: vi.fn(), setDefaultResearchProject: vi.fn() } }))
const mockedApi = vi.mocked(api)

const PROJECTS = [{ pk: 12, name: 'Doñana', acronym: 'DON' }, { pk: 13, name: 'Sierra Nevada', acronym: null }]

function renderSelect(changes = {}, reload = vi.fn()) {
  render(
    <PreferencesContext.Provider value={{ ...preferencesWith({ trapperConfigured: true, defaultResearchProject: 12, ...changes }), reload }}>
      <ResearchProjectSelect />
    </PreferencesContext.Provider>,
  )
  return reload
}

beforeEach(() => {
  vi.clearAllMocks()
  mockedApi.trapperResearchProjects.mockResolvedValue({ results: PROJECTS })
  mockedApi.setDefaultResearchProject.mockResolvedValue({ default_research_project: 13 })
})

describe('ResearchProjectSelect', () => {
  it('says the default research project, and changes it from the list', async () => {
    const reload = renderSelect()
    const button = await screen.findByRole('button', { name: 'Default research project' })
    expect(button).toHaveTextContent('Research project: DON')

    await userEvent.click(button)
    expect(screen.getByRole('option', { name: /DON — Doñana/ })).toHaveAttribute('aria-selected', 'true')
    await userEvent.click(screen.getByRole('option', { name: /Sierra Nevada/ }))

    expect(mockedApi.setDefaultResearchProject).toHaveBeenCalledWith(13)
    await waitFor(() => expect(reload).toHaveBeenCalled())
  })

  it('can clear the default, and says when there is none', async () => {
    renderSelect()
    await userEvent.click(await screen.findByRole('button', { name: 'Default research project' }))
    await userEvent.click(screen.getByRole('button', { name: /no default/i }))
    expect(mockedApi.setDefaultResearchProject).toHaveBeenCalledWith(null)
  })

  it('says when none is set', async () => {
    renderSelect({ defaultResearchProject: null })
    expect(await screen.findByRole('button', { name: 'Default research project' })).toHaveTextContent('No research project')
  })

  it('shows nothing without a Trapper account, or when its projects cannot be read', async () => {
    renderSelect({ trapperConfigured: false })
    expect(screen.queryByRole('button', { name: 'Default research project' })).not.toBeInTheDocument()
    expect(mockedApi.trapperResearchProjects).not.toHaveBeenCalled()
  })

  it('shows nothing when the projects cannot be read', async () => {
    mockedApi.trapperResearchProjects.mockRejectedValue(new Error('unreachable'))
    renderSelect()
    await waitFor(() => expect(mockedApi.trapperResearchProjects).toHaveBeenCalled())
    expect(screen.queryByRole('button', { name: 'Default research project' })).not.toBeInTheDocument()
  })
})
