// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { api } from '../api'
import CamtrapSelectionForm from './CamtrapSelectionForm'
import type { PackageSummary } from '../types'

vi.mock('../api', () => ({ api: { camtrapInspect: vi.fn(), browseFolder: vi.fn() } }))
const mockedApi = vi.mocked(api)

const SUMMARY: PackageSummary = {
  source: 'folder', location: '/data/pkg', title: 'Doñana test', media_license: 'CC-BY-4.0', other_media: 0,
  deployments: [{ deployment_id: 'd1', images: 4, private: 1, missing: 0 }, { deployment_id: 'd2', images: 2, private: 0, missing: 0 }],
}

async function load(summary: PackageSummary = SUMMARY) {
  const onChange = vi.fn()
  mockedApi.camtrapInspect.mockResolvedValue(summary)
  render(<CamtrapSelectionForm onSelectionChange={onChange} />)
  await userEvent.type(screen.getByLabelText('Folder of the package'), '/data/pkg')
  await userEvent.click(screen.getByRole('button', { name: 'Load package' }))
  await screen.findByText(summary.title)
  return onChange
}

beforeEach(() => vi.clearAllMocks())

describe('CamtrapSelectionForm', () => {
  it('chooses every deployment, leaving the not public images out unless asked', async () => {
    const onChange = await load()
    expect(mockedApi.camtrapInspect).toHaveBeenCalledWith('folder', '/data/pkg')
    expect(onChange).toHaveBeenLastCalledWith({
      source: 'folder', location: '/data/pkg', title: 'Doñana test', deployments: ['d1', 'd2'], include_private: false,
    })
    expect(screen.getByText(/1 of the 6 images are marked as not public/)).toHaveTextContent('They are not uploaded.')

    await userEvent.click(screen.getByLabelText('Upload the images marked as not public too'))
    expect(screen.getByText('2 of 2 deployments selected')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('checkbox', { name: 'd2' }))
    expect(onChange).toHaveBeenLastCalledWith(expect.objectContaining({ deployments: ['d1'], include_private: true }))
  })

  it('has nothing to upload while every image is not public', async () => {
    const onChange = await load({ ...SUMMARY, deployments: [{ deployment_id: 'd1', images: 3, private: 3, missing: 0 }] })
    expect(onChange).toHaveBeenLastCalledWith(null)
    await userEvent.click(screen.getByLabelText('Upload the images marked as not public too'))
    expect(onChange).toHaveBeenLastCalledWith(expect.objectContaining({ deployments: ['d1'] }))
  })

  it('forgets the package once its address changes, and says why one is refused', async () => {
    const onChange = await load()
    await userEvent.type(screen.getByLabelText('Folder of the package'), 'x')
    expect(onChange).toHaveBeenLastCalledWith(null)

    mockedApi.camtrapInspect.mockRejectedValue(new Error('Not a valid Camtrap DP'))
    await userEvent.click(screen.getByRole('button', { name: 'Load package' }))
    expect(await screen.findByText('Not a valid Camtrap DP')).toBeInTheDocument()
  })

  it('picks the folder in a dialog and loads it, and says when there is no dialog', async () => {
    const onChange = vi.fn()
    mockedApi.camtrapInspect.mockResolvedValue(SUMMARY)
    mockedApi.browseFolder.mockResolvedValueOnce({ path: '/data/pkg' })
    render(<CamtrapSelectionForm onSelectionChange={onChange} />)
    await userEvent.click(screen.getByRole('button', { name: 'Browse…' }))
    await screen.findByText('Doñana test')
    expect(screen.getByLabelText('Folder of the package')).toHaveValue('/data/pkg')
    expect(mockedApi.camtrapInspect).toHaveBeenCalledWith('folder', '/data/pkg')

    mockedApi.browseFolder.mockRejectedValueOnce(new Error('No folder dialog tool found.'))
    await userEvent.click(screen.getByRole('button', { name: 'Browse…' }))
    expect(await screen.findByText(/No folder dialog tool found. Type the path instead./)).toBeInTheDocument()

    await userEvent.click(screen.getByLabelText('Remote address'))
    expect(screen.queryByRole('button', { name: 'Browse…' })).not.toBeInTheDocument()
  })
})
