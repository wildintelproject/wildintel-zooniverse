// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { api } from '../api'
import BackupPanel from './BackupPanel'

vi.mock('../api', () => ({
  api: { backupUrl: (reports: boolean) => `/api/backup/download?reports=${reports}`, readBackup: vi.fn(), restoreBackup: vi.fn() },
}))

const mockedApi = vi.mocked(api)
const file = new File(['zip'], 'backup.zip', { type: 'application/zip' })
const nothing = { added: 0, replaced: 0, kept: 0 }

beforeEach(() => {
  vi.clearAllMocks()
  mockedApi.readBackup.mockResolvedValue({
    manifest: { format: 'wildintel-zooniverse-backup', version: 1, app_version: '1.2.0' },
    items: [
      { kind: 'configs', id: 'default', name: 'default', here: true },
      { kind: 'reports', id: 'a', name: 'a', here: false },
    ],
  })
  mockedApi.restoreBackup.mockResolvedValue({
    summary: { configs: { ...nothing, kept: 1 }, reports: { ...nothing, added: 1 } },
  })
})

afterEach(() => vi.restoreAllMocks())

const choose = (name: string) => userEvent.click(screen.getByRole('radio', { name }))

describe('BackupPanel', () => {
  it('first asks what to do, with two cards', async () => {
    render(<BackupPanel onRestored={vi.fn()} />)
    expect(screen.getByRole('radio', { name: 'Make a backup' })).toHaveAttribute('aria-checked', 'false')
    expect(screen.queryByRole('link', { name: 'Download backup' })).not.toBeInTheDocument()
    expect(screen.queryByLabelText('Backup file')).not.toBeInTheDocument()
    await choose('Restore a backup')
    expect(screen.getByRole('radio', { name: 'Restore a backup' })).toHaveAttribute('aria-checked', 'true')
    expect(screen.getByLabelText('Backup file')).toBeInTheDocument()
  })

  it('downloads with or without the reports', async () => {
    render(<BackupPanel onRestored={vi.fn()} />)
    await choose('Make a backup')
    expect(screen.queryByText('The reports')).not.toBeInTheDocument()
    const link = screen.getByRole('link', { name: 'Download backup' })
    expect(link).toHaveAttribute('href', '/api/backup/download?reports=false')
    await userEvent.click(screen.getByLabelText(/include the reports/i))
    expect(link).toHaveAttribute('href', '/api/backup/download?reports=true')
    expect(screen.getByText('The reports')).toBeInTheDocument()
  })

  it('shows what a backup holds before restoring it', async () => {
    const onRestored = vi.fn()
    render(<BackupPanel onRestored={onRestored} />)
    await choose('Restore a backup')
    await userEvent.upload(screen.getByLabelText('Backup file'), file)

    expect(await screen.findByText(/: 1, 1 already here/)).toBeInTheDocument()
    expect(mockedApi.restoreBackup).not.toHaveBeenCalled()

    await userEvent.click(screen.getByRole('button', { name: 'Restore' }))
    expect(await screen.findByText('Reports: 1 added, 0 replaced, 0 left as they were.')).toBeInTheDocument()
    expect(mockedApi.restoreBackup).toHaveBeenCalledWith(file, false)
    expect(onRestored).toHaveBeenCalled()
  })

  it('replaces only once confirmed', async () => {
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false)
    render(<BackupPanel onRestored={vi.fn()} />)
    await choose('Restore a backup')
    await userEvent.upload(screen.getByLabelText('Backup file'), file)
    await userEvent.click(await screen.findByLabelText('Replace what is already here too'))
    await userEvent.click(screen.getByRole('button', { name: 'Restore' }))
    expect(mockedApi.restoreBackup).not.toHaveBeenCalled()

    confirm.mockReturnValue(true)
    await userEvent.click(screen.getByRole('button', { name: 'Restore' }))
    expect(mockedApi.restoreBackup).toHaveBeenCalledWith(file, true)
  })

  it('says why a file cannot be restored', async () => {
    mockedApi.readBackup.mockRejectedValue(new Error('That file is not a backup, or it is damaged.'))
    render(<BackupPanel onRestored={vi.fn()} />)
    await choose('Restore a backup')
    await userEvent.upload(screen.getByLabelText('Backup file'), file)
    expect(await screen.findByRole('alert')).toHaveTextContent('not a backup')
  })
})
