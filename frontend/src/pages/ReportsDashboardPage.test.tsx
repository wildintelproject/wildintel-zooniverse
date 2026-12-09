// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { api } from '../api'
import ReportsDashboardPage from './ReportsDashboardPage'
import type { Report, ReportSummary } from '../types'

vi.mock('../api', () => ({
  api: {
    listReports: vi.fn(), getReport: vi.fn(), deleteReport: vi.fn(), deleteOldReports: vi.fn(),
    reportUrl: (id: string, format: string) => `/api/reports/${id}/download?format=${format}`,
  },
}))

const mockedApi = vi.mocked(api)

const UPLOAD: ReportSummary = {
  id: '20261209-101500_upload', kind: 'upload', title: 'Upload of images — Doñana_R0033',
  created_at: '2026-12-09T10:15:00+00:00', finished_at: '2026-12-09T10:20:00+00:00', status: 'done',
  totals: { uploaded: 40, skipped: 2, failed: 1 }, entries_total: 43,
}
const IMPORT: ReportSummary = {
  id: '20261208-090000_export_classifications', kind: 'export_classifications', title: 'Export of classifications — Doñana',
  created_at: '2026-12-08T09:00:00+00:00', finished_at: '2026-12-08T09:00:30+00:00', status: 'error', totals: {}, entries_total: 0,
}
const FULL: Report = {
  ...UPLOAD, parameters: { dry_run: false, subject_set: 'Doñana_R0033' }, outputs: {},
  entries: [{ media_id: 7, file_name: 'IMG_7.JPG', status: 'failed' }],
}

beforeEach(() => {
  vi.clearAllMocks()
  mockedApi.listReports.mockResolvedValue([UPLOAD, IMPORT])
  mockedApi.getReport.mockResolvedValue(FULL)
  mockedApi.deleteReport.mockResolvedValue({ status: 'deleted' })
})

describe('ReportsDashboardPage', () => {
  it('counts the reports by state and lists them with their result', async () => {
    render(<ReportsDashboardPage />)
    const states = within(await screen.findByRole('group', { name: 'Reports by state' }))
    expect(states.getByRole('button', { name: /Completed/ })).toHaveTextContent('1')
    expect(states.getByRole('button', { name: /Error/ })).toHaveTextContent('1')
    expect(screen.getByText('40 uploaded · 2 already there · 1 failed')).toBeInTheDocument()
  })

  it('filters by a state card, by kind and by search', async () => {
    render(<ReportsDashboardPage />)
    const states = within(await screen.findByRole('group', { name: 'Reports by state' }))
    await userEvent.click(states.getByRole('button', { name: /Error/ }))
    expect(screen.queryByText('Upload of images — Doñana_R0033')).not.toBeInTheDocument()
    expect(screen.getByText('Export of classifications — Doñana')).toBeInTheDocument()
    await userEvent.click(states.getByRole('button', { name: /Any state/ }))
    const kinds = within(screen.getByRole('group', { name: 'Kind of report' }))
    await userEvent.click(kinds.getByRole('button', { name: /Image upload/ }))
    expect(screen.queryByText('Export of classifications — Doñana')).not.toBeInTheDocument()
    await userEvent.click(kinds.getByRole('button', { name: /All/ }))
    await userEvent.type(screen.getByLabelText('Search the reports'), 'export')
    expect(screen.queryByText('Upload of images — Doñana_R0033')).not.toBeInTheDocument()
  })

  it('opens a report, offers its downloads and deletes it', async () => {
    render(<ReportsDashboardPage />)
    await userEvent.click(await screen.findByRole('button', { name: 'View Upload of images — Doñana_R0033' }))
    expect(await screen.findByText('IMG_7.JPG')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Download the CSV of Upload of images — Doñana_R0033' }))
      .toHaveAttribute('href', '/api/reports/20261209-101500_upload/download?format=csv')
    await userEvent.click(screen.getByRole('button', { name: 'Delete Upload of images — Doñana_R0033' }))
    await userEvent.click(screen.getByRole('button', { name: 'Delete it' }))
    expect(mockedApi.deleteReport).toHaveBeenCalledWith('20261209-101500_upload')
    expect(screen.queryByText('Upload of images — Doñana_R0033')).not.toBeInTheDocument()
  })

  it('says when there are no reports', async () => {
    mockedApi.listReports.mockResolvedValue([])
    render(<ReportsDashboardPage />)
    expect(await screen.findByText(/There are no reports yet/)).toBeInTheDocument()
  })

  it('deletes the reports older than some days', async () => {
    mockedApi.deleteOldReports.mockResolvedValue({ deleted: 1 })
    render(<ReportsDashboardPage />)
    await userEvent.clear(await screen.findByLabelText('Delete the reports older than'))
    await userEvent.type(screen.getByLabelText('Delete the reports older than'), '30')
    await userEvent.click(screen.getByRole('button', { name: 'Delete' }))
    expect(mockedApi.deleteOldReports).toHaveBeenCalledWith(30)
    expect(await screen.findByText('1 report(s) deleted.')).toBeInTheDocument()
  })
})
