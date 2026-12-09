// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { PreferencesContext, preferencesWith } from '../lib/preferences'
import { api } from '../api'
import UploadCriteriaForm from './UploadCriteriaForm'
import { DEFAULT_CRITERIA } from '../types'
import type { DeploymentCounts } from '../types'
import { PREVIEW_ROWS, SELECTION } from '../test/fixtures'

vi.mock('../api', () => ({ api: { trapperUploadPreview: vi.fn() } }))

const mockedApi = vi.mocked(api)

/** A preview the test drives: send() emits one deployment's counts,
 * finish()/fail() end it — as the backend's stream would. */
function controlledPreview() {
  const handle = {
    send: (_row: DeploymentCounts) => {},
    finish: () => {},
    fail: (_e: Error) => {},
    signal: undefined as AbortSignal | undefined,
  }
  mockedApi.trapperUploadPreview.mockImplementation((_selection, _criteria, onDeployment, signal) => new Promise<void>((resolve, reject) => {
    handle.send = onDeployment
    handle.finish = resolve
    handle.fail = reject
    handle.signal = signal
    signal?.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')))
  }))
  return handle
}

function renderForm(taskId?: string) {
  render(<UploadCriteriaForm selection={SELECTION} initial={DEFAULT_CRITERIA} onCriteriaChange={vi.fn()} taskId={taskId} />)
}

beforeEach(() => {
  vi.clearAllMocks()
})

describe('UploadCriteriaForm', () => {
  it("starts from wildintel-tools' defaults", () => {
    const onChange = vi.fn()
    render(<UploadCriteriaForm selection={SELECTION} initial={DEFAULT_CRITERIA} onCriteriaChange={onChange} />)
    expect(screen.getByLabelText(/images per sequence/i)).toHaveValue('5')
    expect(screen.getByRole('checkbox', { name: /remove humans/i })).toBeChecked()
    expect(screen.getByRole('checkbox', { name: /remove vehicles/i })).not.toBeChecked()
    expect(onChange).toHaveBeenLastCalledWith(DEFAULT_CRITERIA)
  })

  it('is laid out in numbered parts: the sequences, then the observation rules', () => {
    renderForm()
    const heads = screen.getAllByRole('heading', { level: 4 }).map((h) => h.textContent)
    expect(heads).toEqual(['Define the sequences', 'Observation filtering rules'])
    const sequences = screen.getByRole('heading', { name: 'Define the sequences' })
    expect(sequences.parentElement?.previousElementSibling).toHaveTextContent('1')
    expect(screen.getByLabelText('Max. gap within a sequence')).toBeInTheDocument()
    expect(screen.getByLabelText('Images per sequence')).toBeInTheDocument()
    expect(screen.getByRole('checkbox', { name: /only classified images/i })).toBeInTheDocument()
  })

  it('closes a part into its summary, and opens it again', async () => {
    renderForm()
    await userEvent.click(screen.getByRole('button', { name: 'Collapse Define the sequences' }))
    const head = screen.getByRole('heading', { name: 'Define the sequences' })
    expect(head.nextElementSibling).toHaveTextContent('A gap over 90 s starts a new sequence · 5 images of each')
    await userEvent.click(screen.getByRole('button', { name: 'Edit Define the sequences' }))
    expect(head.nextElementSibling).toHaveTextContent(/Images taken close in time/)
  })

  it('reports null while a number is invalid', async () => {
    const onChange = vi.fn()
    render(<UploadCriteriaForm selection={SELECTION} initial={DEFAULT_CRITERIA} onCriteriaChange={onChange} />)
    await userEvent.clear(screen.getByLabelText(/images per sequence/i))
    await userEvent.type(screen.getByLabelText(/images per sequence/i), '0')
    expect(onChange).toHaveBeenLastCalledWith(null)
    expect(screen.getByRole('button', { name: /preview/i })).toBeDisabled()
  })

  it('shows each deployment as soon as it is counted, with a running total', async () => {
    const preview = controlledPreview()
    renderForm()
    await userEvent.click(screen.getByRole('button', { name: /preview/i }))
    expect(mockedApi.trapperUploadPreview).toHaveBeenCalledWith(
      SELECTION, DEFAULT_CRITERIA, expect.any(Function), expect.any(AbortSignal), false, undefined,
    )

    preview.send(PREVIEW_ROWS[0])
    expect(await screen.findByText('R0033-DONA_0001_A')).toBeInTheDocument()
    expect(screen.getByText(/1 of 2 deployments counted/)).toBeInTheDocument()
    expect(within(screen.getByText('Total so far').closest('tr')!).getByText('90')).toBeInTheDocument()

    preview.send(PREVIEW_ROWS[1])
    preview.finish()
    expect(await screen.findByText('Total')).toBeInTheDocument()
    expect(screen.getByRole('region', { name: 'Live estimate' })).toHaveTextContent('350 source images → 220 images kept (70 sequences) · 37.1% reduced')
    expect(screen.getByText('-50 not eligible')).toBeInTheDocument()
    expect(screen.getByText('-76 sequence cap')).toBeInTheDocument()
    expect(screen.getByText('-4 empty/human/vehicle')).toBeInTheDocument()
    expect(screen.queryByText(/deployments counted/)).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: /count again/i })).toBeInTheDocument()
  })

  it('passes the session task_id along, once it has one', async () => {
    controlledPreview()
    renderForm('task-1')
    await userEvent.click(screen.getByRole('button', { name: /preview/i }))
    expect(mockedApi.trapperUploadPreview).toHaveBeenCalledWith(
      SELECTION, DEFAULT_CRITERIA, expect.any(Function), expect.any(AbortSignal), false, 'task-1',
    )
  })

  it('explains what candidates are, following the criteria', async () => {
    const preview = controlledPreview()
    renderForm()
    await userEvent.click(screen.getByRole('button', { name: /preview/i }))
    preview.send(PREVIEW_ROWS[0])
    expect(await screen.findByText(/can be uploaded: their file is public/)).toHaveTextContent('(classified or not)')

    await userEvent.click(screen.getByRole('checkbox', { name: /only classified/i }))
    await userEvent.click(screen.getByRole('button', { name: /^preview sequences/i }))
    preview.send(PREVIEW_ROWS[0])
    expect(await screen.findByText(/can be uploaded: their file is public/)).toHaveTextContent(/other than .unclassified/)
  })

  it('can be stopped, keeping what was already counted', async () => {
    const preview = controlledPreview()
    renderForm()
    await userEvent.click(screen.getByRole('button', { name: /preview/i }))
    preview.send(PREVIEW_ROWS[0])
    await userEvent.click(await screen.findByRole('button', { name: /stop/i }))

    expect(preview.signal?.aborted).toBe(true)
    expect(await screen.findByText(/Stopped/)).toBeInTheDocument()
    expect(screen.getByText('R0033-DONA_0001_A')).toBeInTheDocument()
  })

  it('cancels and forgets the preview when the criteria change', async () => {
    const preview = controlledPreview()
    renderForm()
    await userEvent.click(screen.getByRole('button', { name: /preview/i }))
    preview.send(PREVIEW_ROWS[0])
    await screen.findByText('R0033-DONA_0001_A')

    await userEvent.click(screen.getByRole('checkbox', { name: /only classified/i }))
    expect(preview.signal?.aborted).toBe(true)
    expect(screen.queryByText('R0033-DONA_0001_A')).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: /^preview sequences/i })).toBeEnabled()
  })

  it('shows an error midway, keeping the deployments counted before it', async () => {
    const preview = controlledPreview()
    renderForm()
    await userEvent.click(screen.getByRole('button', { name: /preview/i }))
    preview.send(PREVIEW_ROWS[0])
    preview.fail(new Error('Trapper resource not found.'))
    expect(await screen.findByText('Trapper resource not found.')).toBeInTheDocument()
    expect(screen.getByText('R0033-DONA_0001_A')).toBeInTheDocument()
  })

  it('analyzes each deployment\'s sequences, down to what becomes of each image', async () => {
    const preview = controlledPreview()
    renderForm()
    await userEvent.click(screen.getByRole('button', { name: /analyze sequences/i }))
    expect(mockedApi.trapperUploadPreview.mock.calls[0][4]).toBe(true)

    preview.send({
      ...PREVIEW_ROWS[0],
      sequence_detail: [
        { number: 1, start: '2024-09-04T12:00:00', end: '2024-09-04T12:00:40', duration_s: 40, images: 3,
          order: [1, 2, 3], uploaded: [1, 3], not_sampled: [2], removed_human: [], removed_vehicle: [], collapsed_empty: [] },
        { number: 2, start: '2024-09-04T13:00:00', end: '2024-09-04T13:00:10', duration_s: 10, images: 1,
          order: [4], uploaded: [], not_sampled: [], removed_human: [4], removed_vehicle: [], collapsed_empty: [] },
      ],
    })
    preview.finish()

    await userEvent.click(await screen.findByText(/R0033-DONA_0001_A/))
    const sequences = screen.getByRole('table', { name: 'R0033-DONA_0001_A sequences' })
    expect(within(sequences).getAllByRole('row')).toHaveLength(3) // header + 2

    await userEvent.click(within(sequences).getByText(/▸ 1/))
    // In time order (1, 2, 3), not grouped by status (1, 3 uploaded, then 2).
    expect(within(sequences).getAllByRole('link').map((el) => el.textContent)).toEqual(['1', '2', '3'])
    const image = screen.getByRole('link', { name: '2' })
    expect(image).toHaveAttribute('title', 'Not sampled')
    expect(image).toHaveAttribute('href', 'https://trapper.example.org/storage/resource/media/2/pfile/')
    expect(screen.getByRole('button', { name: /download sequences \(csv\)/i })).toBeInTheDocument()
  })

  it('offers the sequence analysis to experts only', () => {
    const normal = preferencesWith({ mode: 'normal' })
    const { unmount } = render(
      <PreferencesContext.Provider value={normal}>
        <UploadCriteriaForm selection={SELECTION} initial={DEFAULT_CRITERIA} onCriteriaChange={vi.fn()} />
      </PreferencesContext.Provider>,
    )
    expect(screen.getByRole('button', { name: /^preview sequences/i })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /analyze sequences/i })).not.toBeInTheDocument()
    unmount()

    renderForm()
    expect(screen.getByRole('button', { name: /analyze sequences/i })).toBeInTheDocument()
  })

  it('offers the usual values, and says which frames of a sequence are kept', async () => {
    const onChange = vi.fn()
    render(<UploadCriteriaForm selection={SELECTION} initial={DEFAULT_CRITERIA} onCriteriaChange={onChange} />)
    const frames = () => within(screen.getByLabelText('Sampled frames')).getAllByText(/^(\d(st|nd|rd|th)|Middle|Last|…|Every image)$/).map((f) => f.textContent)
    expect(frames()).toEqual(['1st', '2nd', '3rd', 'Middle', 'Last'])

    await userEvent.click(within(screen.getByRole('group', { name: 'Usual gaps' })).getByRole('button', { name: '120s' }))
    expect(screen.getByLabelText(/max\. gap within a sequence/i)).toHaveValue('120')
    expect(onChange).toHaveBeenLastCalledWith({ ...DEFAULT_CRITERIA, max_interval: 120 })

    await userEvent.click(within(screen.getByRole('group', { name: 'Usual counts' })).getByRole('button', { name: '3' }))
    expect(frames()).toEqual(['1st', 'Middle', 'Last'])
    expect(screen.getByText('Max 3 / seq')).toBeInTheDocument()

    await userEvent.click(within(screen.getByRole('group', { name: 'Usual counts' })).getByRole('button', { name: 'All' }))
    expect(screen.getByLabelText(/images per sequence/i)).toHaveValue('All')
    expect(frames()).toEqual(['Every image'])
    expect(onChange).toHaveBeenLastCalledWith(expect.objectContaining({ images_per_sequence: 100000 }))
  })
})
