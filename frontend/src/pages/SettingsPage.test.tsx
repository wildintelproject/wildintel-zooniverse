// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { api } from '../api'
import SettingsPage from './SettingsPage'
import { APP_SETTINGS } from '../test/fixtures'

vi.mock('../api', () => ({
  api: {
    getSettings: vi.fn(), saveSettings: vi.fn(), clearLog: vi.fn(),
    trapperResearchProjects: vi.fn(), zooniverseProjects: vi.fn(), zooniverseWorkflows: vi.fn(), checkForUpdate: vi.fn(), checkVersion: vi.fn(), trapperTestConnection: vi.fn(), zooniverseTestConnection: vi.fn(), configs: vi.fn(), addConfig: vi.fn(), activateConfig: vi.fn(), openConfigFolder: vi.fn(), listReports: vi.fn(),
  },
}))

const mockedApi = vi.mocked(api)

beforeEach(() => {
  vi.clearAllMocks()
  mockedApi.getSettings.mockResolvedValue(APP_SETTINGS)
  mockedApi.checkVersion.mockResolvedValue({ current: '0.1.0' })
  mockedApi.trapperResearchProjects.mockResolvedValue({ results: [{ pk: 12, name: 'Doñana', acronym: 'DON' }, { pk: 13, name: 'Sierra Nevada' }] })
  mockedApi.zooniverseProjects.mockResolvedValue({ results: [{ id: 345, display_name: 'Doñana camera traps', slug: 'u/dona' }] })
  mockedApi.zooniverseWorkflows.mockResolvedValue({ results: [
    { id: 29186, display_name: 'Doñana National Park', active: true, exportable: true },
    { id: 5, display_name: 'Old test workflow', active: false, exportable: false },
  ] })
  mockedApi.saveSettings.mockImplementation(async (update) => ({
    GENERAL: { ...APP_SETTINGS.GENERAL, ...update.GENERAL },
    TRAPPER: { ...APP_SETTINGS.TRAPPER, ...update.TRAPPER },
    ZOONIVERSE: { ...APP_SETTINGS.ZOONIVERSE, ...update.ZOONIVERSE, has_password: !!update.ZOONIVERSE.user_password },
    SEQUENCES: update.SEQUENCES,
  }))
})

const section = (name: string) => userEvent.click(screen.getByRole('button', { name }))

describe('SettingsPage', () => {
  it('shows one section at a time, from the sidebar', async () => {
    render(<SettingsPage onClose={vi.fn()} />)
    expect(await screen.findByRole('radio', { name: /^Info/ })).toBeChecked()
    expect(screen.getByRole('button', { name: 'General' })).toHaveAttribute('aria-current', 'page')
    await section('Data sources')
    expect(screen.getByLabelText('URL')).toHaveValue('https://trapper.example.org')
    expect(screen.getByRole('button', { name: 'Data sources' })).toHaveAttribute('aria-current', 'page')
    expect(screen.getByLabelText('Parallel downloads')).toHaveValue('4')
    expect(screen.getByLabelText('Password')).toHaveValue('')
    expect(screen.getByText(/a password is saved — leave it blank to keep it/i)).toBeInTheDocument()

    await section('Citizen Science')
    expect(screen.queryByLabelText('URL')).not.toBeInTheDocument()
    expect(screen.getByLabelText('Attempts per upload')).toHaveValue('5')
    expect(screen.getByText(/no password saved yet/i)).toBeInTheDocument()

    await section('Sequences')
    expect(screen.getByLabelText('Max. gap within a sequence')).toHaveValue('90')
    expect(screen.getByRole('checkbox', { name: 'Remove humans' })).toBeChecked()
    expect(screen.getByRole('checkbox', { name: 'Remove vehicles' })).not.toBeChecked()
  })

  it('saves every section at once, a blank password keeping the saved one', async () => {
    render(<SettingsPage onClose={vi.fn()} />)
    await screen.findByRole('radiogroup', { name: 'Level' })
    await section('Data sources')
    const workers = screen.getByLabelText('Parallel downloads')
    await userEvent.clear(workers)
    await userEvent.type(workers, '8')
    await section('Citizen Science')
    await userEvent.type(screen.getByLabelText('Username'), 'bob')
    await userEvent.type(screen.getByLabelText('Password'), 'pw')
    await userEvent.type(screen.getByLabelText('Folder'), '  ~/exports  ')
    await section('Sequences')
    await userEvent.click(screen.getByRole('checkbox', { name: 'Remove vehicles' }))
    await userEvent.click(screen.getByRole('button', { name: 'Save' }))

    expect(mockedApi.saveSettings).toHaveBeenCalledWith({
      GENERAL: { mode: 'expert', log_level: 'INFO', show_welcome: true },
      TRAPPER: {
        base_url: 'https://trapper.example.org', user_name: 'alice', user_password: '', default_research_project: null,
        download_workers: 8, download_attempts: 5, download_retry_delay: 15,
      },
      ZOONIVERSE: {
        user_name: 'bob', user_password: 'pw', default_project: null, default_workflow: null, upload_workers: 4, upload_attempts: 5, upload_retry_delay: 30,
        export_classified_by: 'zooniverse@wildintel-project.org', export_max_file_size_mb: 1.5, export_import_timeout: 600, export_output_dir: '~/exports',
      },
      SEQUENCES: { ...APP_SETTINGS.SEQUENCES, remove_middle_vehicles: true },
    })
    expect(await screen.findByText('Settings saved.')).toBeInTheDocument()
    await section('Citizen Science')
    // The password isn't kept in the form once saved.
    expect(screen.getByLabelText('Password')).toHaveValue('')
  })

  it('marks an invalid value, and its section in the sidebar, and cannot save', async () => {
    render(<SettingsPage onClose={vi.fn()} />)
    await screen.findByRole('radiogroup', { name: 'Level' })
    await section('Data sources')
    const attempts = screen.getByLabelText('Attempts per download')
    await userEvent.clear(attempts)
    await userEvent.type(attempts, '0')
    expect(screen.getByText('A whole number from 1 to 20.')).toBeInTheDocument()
    expect(screen.getByTitle('Has an invalid value')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Save' })).toBeDisabled()

    // Still marked from another section.
    await section('Sequences')
    expect(screen.getByTitle('Has an invalid value')).toBeInTheDocument()
    expect(screen.getByText(/fix the values marked in red/i)).toBeInTheDocument()
  })

  it('sets the log level, and shows where the log file is', async () => {
    render(<SettingsPage onClose={vi.fn()} />)
    await screen.findByRole('radiogroup', { name: 'Level' })
    expect(screen.getByText(APP_SETTINGS.GENERAL.log_file)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /download log/i })).toHaveAttribute('href', '/api/settings/log')

    await userEvent.click(screen.getByRole('radio', { name: /^Debug/ }))
    expect(screen.getByRole('radio', { name: /^Debug/ })).toBeChecked()
    await userEvent.click(screen.getByRole('button', { name: 'Save' }))
    expect(mockedApi.saveSettings.mock.calls[0][0].GENERAL).toEqual({ mode: 'expert', log_level: 'DEBUG', show_welcome: true })
  })

  it('clears the log only once confirmed', async () => {
    mockedApi.clearLog.mockResolvedValue({ deleted: 2 })
    render(<SettingsPage onClose={vi.fn()} />)
    await userEvent.click(await screen.findByRole('button', { name: 'Clear log' }))
    expect(mockedApi.clearLog).not.toHaveBeenCalled()
    expect(screen.getByText(/can.t be undone/)).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: 'Cancel' }))
    expect(screen.queryByText(/can.t be undone/)).not.toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: 'Clear log' }))
    await userEvent.click(screen.getByRole('button', { name: /yes, clear it/i }))
    expect(mockedApi.clearLog).toHaveBeenCalledOnce()
    expect(await screen.findByText(/Log cleared — a new one starts now/)).toBeInTheDocument()
  })

  it('says when the environment overrides the log level', async () => {
    mockedApi.getSettings.mockResolvedValue({ ...APP_SETTINGS, GENERAL: { ...APP_SETTINGS.GENERAL, log_level_override: 'DEBUG' } })
    render(<SettingsPage onClose={vi.fn()} />)
    expect(await screen.findByText(/WILDINTEL_ZOONIVERSE_WEB_LOG_LEVEL/)).toBeInTheDocument()
  })

  it('opens with the app, its version and the places to go for help', async () => {
    render(<SettingsPage onClose={vi.fn()} />)
    expect(await screen.findByRole('heading', { name: 'WildINTEL Zooniverse' })).toBeInTheDocument()
    expect(await screen.findByLabelText('Version')).toHaveTextContent('Version 0.1.0')
    expect(screen.getByRole('button', { name: 'Check for updates' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /documentation/i })).toHaveAttribute('href', expect.stringContaining('wildintelproject.github.io'))
    expect(screen.getByRole('link', { name: /^GitHub/ })).toHaveAttribute('href', 'https://github.com/wildintelproject/wildintel-zooniverse')
    expect(screen.getByRole('link', { name: /what.s new/i })).toHaveAttribute('href', 'https://github.com/wildintelproject/wildintel-zooniverse/releases')
    const report = screen.getByRole('link', { name: /report a problem/i })
    expect(report).toHaveAttribute('href', expect.stringContaining('/issues/new?body='))
    expect(decodeURIComponent(report.getAttribute('href') ?? '')).toContain('**Version:** 0.1.0')
  })

  it('goes back', async () => {
    const onClose = vi.fn()
    render(<SettingsPage onClose={onClose} />)
    await userEvent.click(screen.getByRole('button', { name: 'Back' }))
    expect(onClose).toHaveBeenCalled()
  })
  const CONFIGS = [
    { id: 'default', name: 'Default config', path: '/home/me/.config/wildintel-zooniverse/settings.toml', active: true },
  ]

  it('lists the configs with their folder and download buttons', async () => {
    mockedApi.configs.mockResolvedValue(CONFIGS)
    mockedApi.openConfigFolder.mockResolvedValue({ ok: true })
    render(<SettingsPage onClose={vi.fn()} />)
    await section('Config')
    expect(await screen.findByText('In use')).toBeInTheDocument()
    // as the uploader's: a warning about the passwords, the count, a button to add one, and no Save (a config acts at once)
    expect(screen.getByText(/keep your passwords as plain text/)).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: /Your configs/ })).toHaveTextContent('1')
    expect(screen.getByRole('button', { name: 'New config' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Save' })).not.toBeInTheDocument()
    expect(screen.getByLabelText('Default config file location')).toHaveTextContent('/home/me/.config/wildintel-zooniverse/settings.toml')
    expect(screen.getByRole('link', { name: 'Download Default config' })).toHaveAttribute('href', '/api/settings/configs/default/download')
    expect(screen.queryByRole('button', { name: 'Use Default config' })).not.toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: 'Open Default config folder' }))

    expect(mockedApi.openConfigFolder).toHaveBeenCalledWith('default')
  })

  it('adds a config from the + button, named by the user', async () => {
    mockedApi.configs.mockResolvedValue(CONFIGS)
    mockedApi.addConfig.mockResolvedValue([...CONFIGS, { id: 'project-b', name: 'project-b', path: '/x/configs/project-b.toml', active: false }])
    render(<SettingsPage onClose={vi.fn()} />)
    await section('Config')
    await userEvent.click(await screen.findByRole('button', { name: 'New config' }))
    expect(screen.getByRole('button', { name: 'Create' })).toBeDisabled()
    await userEvent.type(screen.getByLabelText('Config name'), 'Project B')
    await userEvent.click(screen.getByRole('button', { name: 'Create' }))

    expect(mockedApi.addConfig).toHaveBeenCalledWith('Project B')
    expect(await screen.findByText('project-b')).toBeInTheDocument()
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  it('switches to another config and reloads the settings from it', async () => {
    const other = { id: 'b', name: 'b', path: '/x/configs/b.toml', active: false }
    mockedApi.configs.mockResolvedValue([...CONFIGS, other])
    mockedApi.activateConfig.mockResolvedValue([{ ...CONFIGS[0], active: false }, { ...other, active: true }])
    render(<SettingsPage onClose={vi.fn()} />)
    await section('Config')
    mockedApi.getSettings.mockClear()
    await userEvent.click(await screen.findByRole('button', { name: 'Use b' }))

    expect(mockedApi.activateConfig).toHaveBeenCalledWith('b')
    await waitFor(() => expect(mockedApi.getSettings).toHaveBeenCalledOnce())
    expect(screen.queryByRole('button', { name: 'Use b' })).not.toBeInTheDocument()
  })

  const CHECK = { current: '0.1.0', latest: '0.1.0', update_available: false, release_url: null, download_url: null, error: null }

  it('checks for updates and says when the app is up to date', async () => {
    mockedApi.checkForUpdate.mockResolvedValue(CHECK)
    render(<SettingsPage onClose={vi.fn()} />)

    await userEvent.click(await screen.findByRole('button', { name: 'Check for updates' }))

    expect(await screen.findByText(/up to date \(version 0\.1\.0\)/)).toBeInTheDocument()
  })

  it('offers the download when a newer version exists', async () => {
    mockedApi.checkForUpdate.mockResolvedValue({
      ...CHECK, latest: '0.2.0', update_available: true,
      release_url: 'https://github.com/x/releases/v0.2.0', download_url: 'https://dl/app-0.2.0-linux-x86_64.AppImage',
    })
    render(<SettingsPage onClose={vi.fn()} />)

    await userEvent.click(await screen.findByRole('button', { name: 'Check for updates' }))

    expect(await screen.findByRole('link', { name: 'Tap to download 0.2.0' })).toHaveAttribute('href', 'https://dl/app-0.2.0-linux-x86_64.AppImage')
  })

  it('offers a retry when the check fails, and recovers on the next try', async () => {
    mockedApi.checkForUpdate.mockResolvedValueOnce({ ...CHECK, latest: null, error: 'Could not check for updates: offline' })
    mockedApi.checkForUpdate.mockResolvedValueOnce(CHECK)
    render(<SettingsPage onClose={vi.fn()} />)

    await userEvent.click(await screen.findByRole('button', { name: 'Check for updates' }))
    expect(await screen.findByText(/offline/)).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Tap to retry' }))

    expect(await screen.findByText(/up to date/)).toBeInTheDocument()
    expect(screen.queryByText(/offline/)).not.toBeInTheDocument()
  })

  it('tests the Trapper connection with what is typed, without saving it', async () => {
    mockedApi.trapperTestConnection.mockResolvedValue({ ok: true, research_projects_count: 3 })
    render(<SettingsPage onClose={vi.fn()} />)
    await section('Data sources')

    await userEvent.type(await screen.findByLabelText('Password'), 's3cret')
    await userEvent.click(screen.getByRole('button', { name: 'Test connection' }))

    expect(await screen.findByText('Connected — 3 research projects visible.')).toBeInTheDocument()
    expect(mockedApi.trapperTestConnection).toHaveBeenCalledWith(
      expect.objectContaining({ password: 's3cret' }), false,
    )
    expect(mockedApi.saveSettings).not.toHaveBeenCalled()
  })

  it('says why the Trapper connection failed, and forgets it once a value changes', async () => {
    mockedApi.trapperTestConnection.mockRejectedValue(new Error('Incorrect Trapper username or password.'))
    render(<SettingsPage onClose={vi.fn()} />)
    await section('Data sources')

    await userEvent.click(await screen.findByRole('button', { name: 'Test connection' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Incorrect Trapper username or password.')

    await userEvent.type(screen.getByLabelText('Password'), 'x')
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('tests the Zooniverse connection with what is typed, without saving it', async () => {
    mockedApi.zooniverseTestConnection.mockResolvedValue({ ok: true, login: 'alice', display_name: 'Alice Smith' })
    render(<SettingsPage onClose={vi.fn()} />)
    await section('Citizen Science')

    await userEvent.type(await screen.findByLabelText('Password'), 's3cret')
    await userEvent.click(screen.getByRole('button', { name: 'Test connection' }))

    expect(await screen.findByText('Connected as Alice Smith.')).toBeInTheDocument()
    expect(mockedApi.zooniverseTestConnection).toHaveBeenCalledWith(expect.objectContaining({ password: 's3cret' }), false)
    expect(mockedApi.saveSettings).not.toHaveBeenCalled()
  })

  it('has the reports as a section of its own, in expert mode', async () => {
    mockedApi.listReports.mockResolvedValue([])
    render(<SettingsPage onClose={vi.fn()} />)
    await screen.findByRole('radiogroup', { name: 'Mode' })
    await section('Reports')
    expect(await screen.findByText(/There are no reports yet/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Save' })).not.toBeInTheDocument()
  })

  it('chooses the mode, and the normal one hides the advanced options once saved', async () => {
    render(<SettingsPage onClose={vi.fn()} />)
    await screen.findByRole('radiogroup', { name: 'Mode' })
    expect(screen.getByRole('radio', { name: /^Expert/ })).toBeChecked()
    for (const name of ['Backup', 'Reports', 'Config']) expect(screen.getByRole('button', { name })).toBeInTheDocument()
    expect(screen.getByRole('radiogroup', { name: 'Level' })).toBeInTheDocument()

    await userEvent.click(screen.getByRole('radio', { name: /^Normal/ }))
    // not yet: it applies once saved
    expect(screen.getByRole('radiogroup', { name: 'Level' })).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Save' }))

    expect(mockedApi.saveSettings.mock.calls[0][0].GENERAL.mode).toBe('normal')
    await waitFor(() => expect(screen.queryByRole('radiogroup', { name: 'Level' })).not.toBeInTheDocument())
    for (const name of ['Backup', 'Reports', 'Config']) expect(screen.queryByRole('button', { name })).not.toBeInTheDocument()
    await section('Data sources')
    expect(screen.queryByLabelText('Parallel downloads')).not.toBeInTheDocument()
    expect(screen.getByLabelText('URL')).toBeInTheDocument()
    await section('Citizen Science')
    expect(screen.queryByLabelText('Parallel uploads')).not.toBeInTheDocument()
  })

  it('chooses the default research project and Zooniverse project from the saved accounts', async () => {
    render(<SettingsPage onClose={vi.fn()} />)
    await screen.findByRole('radiogroup', { name: 'Mode' })
    await section('Data sources')
    await userEvent.selectOptions(await screen.findByRole('combobox', { name: 'Research project' }), '12')
    await section('Citizen Science')
    await userEvent.selectOptions(await screen.findByRole('combobox', { name: 'Zooniverse project' }), '345')
    await userEvent.click(screen.getByRole('button', { name: 'Save' }))

    const update = mockedApi.saveSettings.mock.calls[0][0]
    expect([update.TRAPPER.default_research_project, update.ZOONIVERSE.default_project]).toEqual([12, 345])
  })

  it('chooses a default workflow of the default project, and clears it when the project changes', async () => {
    render(<SettingsPage onClose={vi.fn()} />)
    await screen.findByRole('radiogroup', { name: 'Mode' })
    await section('Citizen Science')
    // a workflow belongs to a project: without one it cannot be chosen
    expect(await screen.findByRole('combobox', { name: 'Zooniverse workflow' })).toBeDisabled()
    expect(screen.getByText(/choose a project first/i)).toBeInTheDocument()

    await userEvent.selectOptions(screen.getByRole('combobox', { name: 'Zooniverse project' }), '345')
    const workflow = screen.getByRole('combobox', { name: 'Zooniverse workflow' })
    await waitFor(() => expect(workflow).toBeEnabled())
    expect(mockedApi.zooniverseWorkflows).toHaveBeenCalledWith({ username: '', password: '' }, 345)
    await userEvent.selectOptions(workflow, '29186')
    await userEvent.click(screen.getByRole('button', { name: 'Save' }))
    expect(mockedApi.saveSettings.mock.calls[0][0].ZOONIVERSE).toMatchObject({ default_project: 345, default_workflow: 29186 })

    // no project, no workflow
    await userEvent.selectOptions(screen.getByRole('combobox', { name: 'Zooniverse project' }), '')
    await userEvent.click(screen.getByRole('button', { name: 'Save' }))
    expect(mockedApi.saveSettings.mock.calls[1][0].ZOONIVERSE).toMatchObject({ default_project: null, default_workflow: null })
  })

  it('keeps a saved default project the account no longer lists, and says when the list could not load', async () => {
    mockedApi.getSettings.mockResolvedValue({ ...APP_SETTINGS, TRAPPER: { ...APP_SETTINGS.TRAPPER, default_research_project: 99 } })
    mockedApi.trapperResearchProjects.mockRejectedValue(new Error('Could not connect to the Trapper server'))
    render(<SettingsPage onClose={vi.fn()} />)
    await screen.findByRole('radiogroup', { name: 'Mode' })
    await section('Data sources')
    expect(await screen.findByText(/save the account first/i)).toBeInTheDocument()
    expect(screen.getByRole('combobox', { name: 'Research project' })).toHaveValue('99')
  })
})
