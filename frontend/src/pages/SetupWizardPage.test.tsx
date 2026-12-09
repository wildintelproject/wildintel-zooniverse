// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { api } from '../api'
import { APP_SETTINGS } from '../test/fixtures'
import SetupWizardPage from './SetupWizardPage'

vi.mock('../api', () => ({
  api: {
    getSettings: vi.fn(), saveSettings: vi.fn(), trapperTestConnection: vi.fn(), zooniverseTestConnection: vi.fn(),
    trapperResearchProjects: vi.fn(), zooniverseProjects: vi.fn(),
  },
}))
const mockedApi = vi.mocked(api)

const EMPTY = {
  ...APP_SETTINGS,
  GENERAL: { ...APP_SETTINGS.GENERAL, mode: 'normal' as const },
  TRAPPER: { ...APP_SETTINGS.TRAPPER, base_url: null, user_name: null, has_password: false },
}

beforeEach(() => {
  vi.clearAllMocks()
  mockedApi.getSettings.mockResolvedValue(EMPTY)
  mockedApi.saveSettings.mockResolvedValue(EMPTY)
  mockedApi.trapperTestConnection.mockResolvedValue({ ok: true, research_projects_count: 3 })
  mockedApi.zooniverseTestConnection.mockResolvedValue({ ok: true, login: 'bob', display_name: 'Bob' })
  mockedApi.trapperResearchProjects.mockResolvedValue({ results: [{ pk: 2, name: 'Doñana', acronym: 'DONA' }] })
  mockedApi.zooniverseProjects.mockResolvedValue({ results: [{ id: 99, display_name: 'Camera traps', slug: 'x/camera-traps' }] })
})

const next = () => userEvent.click(screen.getAllByRole('button', { name: /^(next|skip)$/i }).at(-1)!)

describe('SetupWizardPage', () => {
  it('asks for the mode, both accounts and the default projects, then saves them all', { timeout: 20000 }, async () => {
    const onDone = vi.fn()
    render(<SetupWizardPage onDone={onDone} />)

    await userEvent.click(screen.getByRole('radio', { name: /expert/i }))
    await next()

    await userEvent.type(screen.getByLabelText('Trapper URL'), 'https://trapper.example.org')
    await userEvent.type(screen.getByLabelText('Trapper username'), 'alice')
    await userEvent.type(screen.getByLabelText('Trapper password'), 'pw1')
    expect(screen.getAllByRole('button', { name: /^next$|^skip$/i }).at(-1)!).toBeDisabled()   // asked for, not checked
    await userEvent.click(screen.getByRole('button', { name: 'Test the Trapper connection' }))
    expect(await screen.findByText('Connected — 3 research projects visible.')).toBeInTheDocument()
    expect(mockedApi.trapperTestConnection).toHaveBeenCalledWith({ url: 'https://trapper.example.org', username: 'alice', password: 'pw1' }, false)
    await next()

    await userEvent.type(screen.getByLabelText('Zooniverse username'), 'bob')
    await userEvent.type(screen.getByLabelText('Zooniverse password'), 'pw2')
    await userEvent.click(screen.getByRole('button', { name: 'Test the Zooniverse connection' }))
    expect(await screen.findByText('Connected as Bob.')).toBeInTheDocument()
    await next()

    await userEvent.click(await screen.findByLabelText('Research project'))
    await userEvent.click(await screen.findByRole('option', { name: 'DONA — Doñana' }))
    await userEvent.click(await screen.findByLabelText('Zooniverse project'))
    await userEvent.click(await screen.findByRole('option', { name: 'Camera traps' }))
    await next()

    expect(screen.getByRole('region', { name: 'What is going to be done' })).toBeInTheDocument()
    expect(within(screen.getByRole('table', { name: 'Plan' })).getByText('alice at https://trapper.example.org')).toBeInTheDocument()
    expect(mockedApi.saveSettings).not.toHaveBeenCalled()   // nothing is saved until it is confirmed
    await userEvent.click(screen.getByRole('button', { name: 'Save the setup' }))

    await waitFor(() => expect(onDone).toHaveBeenCalled())
    const saved = mockedApi.saveSettings.mock.calls[0][0]
    expect(saved.GENERAL.mode).toBe('expert')
    expect(saved.TRAPPER).toMatchObject({ base_url: 'https://trapper.example.org', user_name: 'alice', user_password: 'pw1', default_research_project: 2 })
    expect(saved.ZOONIVERSE).toMatchObject({ user_name: 'bob', user_password: 'pw2', default_project: 99 })
    expect(saved.SEQUENCES).toEqual(APP_SETTINGS.SEQUENCES)
  })

  it('does not go on while an account is asked for but not checked, and a wrong one says why', async () => {
    mockedApi.trapperTestConnection.mockRejectedValue(new Error('Wrong password.'))
    render(<SetupWizardPage onDone={vi.fn()} />)
    await next()
    await userEvent.type(screen.getByLabelText('Trapper URL'), 'https://t.example.org')
    await userEvent.type(screen.getByLabelText('Trapper username'), 'alice')
    await userEvent.click(screen.getByRole('button', { name: 'Test the Trapper connection' }))
    expect(await screen.findByText('Wrong password.')).toBeInTheDocument()
    expect(screen.getAllByRole('button', { name: /^next$|^skip$/i }).at(-1)!).toBeDisabled()
  })

  it('can leave the accounts blank and saves only the way of working', async () => {
    const onDone = vi.fn()
    render(<SetupWizardPage onDone={onDone} />)
    await next()
    await next()   // Trapper: skipped
    await next()   // Zooniverse: skipped; no default projects to choose
    const plan = within(screen.getByRole('table', { name: 'Plan' }))
    expect(plan.getAllByText('Not set')).toHaveLength(2)
    await userEvent.click(screen.getByRole('button', { name: 'Save the setup' }))
    await waitFor(() => expect(onDone).toHaveBeenCalled())
    const saved = mockedApi.saveSettings.mock.calls[0][0]
    expect(saved.TRAPPER).toMatchObject({ base_url: null, user_name: null, user_password: '' })
  })

  it('starts from what is saved: its password is kept when left blank', async () => {
    mockedApi.getSettings.mockResolvedValue(APP_SETTINGS)
    render(<SetupWizardPage onDone={vi.fn()} />)
    await next()
    await waitFor(() => expect(screen.getByLabelText('Trapper URL')).toHaveValue('https://trapper.example.org'))
    expect(screen.getByLabelText('Trapper username')).toHaveValue('alice')
    expect(screen.getAllByRole('button', { name: /^next$/i }).at(-1)).toBeEnabled()   // the saved password is kept
  })

  it('shows what is going to be saved, and can be left for now at the first run', async () => {
    const onSkip = vi.fn()
    render(<SetupWizardPage onDone={vi.fn()} onSkip={onSkip} />)
    await userEvent.click(screen.getByRole('button', { name: 'Skip for now' }))
    expect(onSkip).toHaveBeenCalled()
  })
})
