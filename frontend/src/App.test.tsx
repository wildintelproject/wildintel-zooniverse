// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import App from './App'
import { api } from './api'
import { APP_SETTINGS } from './test/fixtures'

vi.mock('./api', () => ({
  ACCESS_REFUSED: 'wildintel-access-refused',
  api: { checkHealth: vi.fn(), checkVersion: vi.fn(), listSessions: vi.fn(), getSettings: vi.fn(), trapperResearchProjects: vi.fn() },
}))
const mockedApi = vi.mocked(api, true)

describe('App', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockedApi.checkHealth.mockResolvedValue(true)
    mockedApi.trapperResearchProjects.mockResolvedValue({ results: [] })
    mockedApi.checkVersion.mockRejectedValue(new Error('offline'))
    mockedApi.listSessions.mockResolvedValue([])
  })

  it('opens on the welcome page', async () => {
    mockedApi.getSettings.mockResolvedValue(APP_SETTINGS)
    render(<App />)
    expect(await screen.findByRole('button', { name: /get started/i })).toBeInTheDocument()
  })

  it('opens straight on the wizard when the welcome page is turned off', async () => {
    mockedApi.getSettings.mockResolvedValue({ ...APP_SETTINGS, GENERAL: { ...APP_SETTINGS.GENERAL, show_welcome: false } })
    render(<App />)
    expect(await screen.findByText(/what do you want to do/i)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /get started/i })).not.toBeInTheDocument()
  })

  it('opens on the initial setup when no account is saved, and the welcome page once it is skipped', async () => {
    mockedApi.getSettings.mockResolvedValue({
      ...APP_SETTINGS, TRAPPER: { ...APP_SETTINGS.TRAPPER, base_url: null, user_name: null, has_password: false },
    })
    render(<App />)
    expect(await screen.findByRole('heading', { name: 'Initial setup' })).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Skip for now' }))
    expect(await screen.findByRole('button', { name: /get started/i })).toBeInTheDocument()
  })

  it('does not ask before leaving the list of utilities, but does inside one', async () => {
    mockedApi.getSettings.mockResolvedValue({ ...APP_SETTINGS, GENERAL: { ...APP_SETTINGS.GENERAL, show_welcome: false } })
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false)
    render(<App />)
    await userEvent.click(await screen.findByRole('button', { name: /utilities/i }))
    expect(await screen.findByRole('heading', { name: 'Utilities' })).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Menu' }))
    expect(confirm).not.toHaveBeenCalled()
    expect(await screen.findByText(/what do you want to do/i)).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: /utilities/i }))
    await userEvent.click(await screen.findByRole('button', { name: /initial setup/i }))
    await userEvent.click(screen.getByRole('button', { name: 'Menu' }))
    expect(confirm).toHaveBeenCalledTimes(1)
    confirm.mockRestore()
  })
})
