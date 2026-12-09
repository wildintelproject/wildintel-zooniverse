// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { act, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { api } from '../api'
import ValidationPage from './ValidationPage'
import type { ValidationEvent, ValidationReport } from '../types'
import {
  APP_SETTINGS, CLASSIFICATION_PROJECTS, COLLECTIONS, DEPLOYMENTS, RESEARCH_PROJECTS, SUBJECT_SETS, ZOONIVERSE_PROJECTS,
} from '../test/fixtures'

vi.mock('../api', () => ({
  api: {
    zooniverseGetConfig: vi.fn(),
    zooniverseTestConnection: vi.fn(),
    zooniverseProjects: vi.fn(),
    zooniverseSubjectSets: vi.fn(),
    trapperGetConfig: vi.fn(),
    trapperTestConnection: vi.fn(),
    trapperResearchProjects: vi.fn(),
    trapperClassificationProjects: vi.fn(),
    trapperCollections: vi.fn(),
    trapperDeployments: vi.fn(),
    trapperUploadPreview: vi.fn(),
    getSettings: vi.fn(),
    validateSubjectSet: vi.fn(),
  },
}))

const mockedApi = vi.mocked(api)

const REPORT: ValidationReport = {
  subject_set: { id: 128950, name: 'Kittehs' },
  subjects: 5, media: 3,
  uploaded: [{ media_id: 1, subject_ids: [101, 102] }, { media_id: 2, subject_ids: [103] }, { media_id: 9, subject_ids: [104] }],
  duplicated: [{ media_id: 1, subject_ids: [101, 102] }],
  unmatched: [105],
  metadata_issues: [{ subject_id: 103, media_id: 2, issues: ['link: expected \'a\', got \'b\''] }],
  compared: true, expected: 3,
  missing: [{ media_id: 3, deployment_id: 'R0033-DONA_0001_A', file_name: 'IMG_3.JPG' }],
  extra: [{ media_id: 9, subject_ids: [104] }],
  deployments: [{ deployment_id: 'R0033-DONA_0001_A', expected: 3, uploaded: 2, missing: 1 }],
}

function controlledValidation() {
  const handle = { send: (_e: ValidationEvent) => {}, finish: () => {} }
  mockedApi.validateSubjectSet.mockImplementation((_c, _id, _t, onEvent, signal) => new Promise<void>((resolve, reject) => {
    handle.send = (event) => act(() => onEvent(event))
    handle.finish = () => act(resolve)
    signal?.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')))
  }))
  return handle
}

beforeEach(() => {
  vi.clearAllMocks()
  mockedApi.zooniverseGetConfig.mockResolvedValue({ user_name: 'SimSan', has_password: true })
  mockedApi.zooniverseTestConnection.mockResolvedValue({ ok: true, login: 'SimSan', display_name: 'SimSan' })
  mockedApi.zooniverseProjects.mockResolvedValue({ results: ZOONIVERSE_PROJECTS })
  mockedApi.zooniverseSubjectSets.mockResolvedValue({ results: SUBJECT_SETS })
  mockedApi.trapperGetConfig.mockResolvedValue({ base_url: 'https://trapper.example.org', user_name: 'alice', has_password: true })
  mockedApi.trapperTestConnection.mockResolvedValue({ ok: true, research_projects_count: 1 })
  mockedApi.trapperResearchProjects.mockResolvedValue({ results: RESEARCH_PROJECTS })
  mockedApi.trapperClassificationProjects.mockResolvedValue({ results: CLASSIFICATION_PROJECTS })
  mockedApi.trapperCollections.mockResolvedValue({ results: COLLECTIONS })
  mockedApi.trapperDeployments.mockResolvedValue({ results: DEPLOYMENTS })
  mockedApi.getSettings.mockResolvedValue({ ...APP_SETTINGS, SEQUENCES: { ...APP_SETTINGS.SEQUENCES, max_interval: 300 } })
})

async function chooseSubjectSet() {
  await userEvent.click(await screen.findByLabelText('Project'))
  await userEvent.click(await screen.findByRole('option', { name: /European Camera Trap Project/ }))
  await userEvent.click(await screen.findByLabelText('Subject set'))
  await userEvent.click(await screen.findByRole('option', { name: /#128950/ }))
  await userEvent.click(screen.getByRole('button', { name: /continue to the checks/i }))
}

describe('ValidationPage', () => {
  it('checks the subject set on its own, and reports what it found', async () => {
    const run = controlledValidation()
    render(<ValidationPage onBack={vi.fn()} />)
    await chooseSubjectSet()
    await userEvent.click(screen.getByRole('button', { name: /^run check$/i }))

    expect(mockedApi.validateSubjectSet).toHaveBeenCalledWith(
      { username: '', password: '' }, 128950, null, expect.any(Function), expect.any(AbortSignal),
    )
    run.send({ type: 'subjects', id: 128950, name: 'Kittehs', total: 5 })
    run.send({ type: 'progress', phase: 'subjects', done: 2 })
    expect(screen.getByRole('progressbar', { name: 'Subjects listed' })).toHaveAttribute('aria-valuenow', '40')

    const { missing: _m, extra: _e, deployments: _d, expected: _x, ...alone } = REPORT
    run.send({ type: 'report', ...alone, compared: false })
    run.send({ type: 'done' })
    await run.finish()

    expect(screen.getByText('Check completed')).toBeInTheDocument()
    expect(screen.getByText(/Kittehs: 3 finding\(s\)/)).toBeInTheDocument()
    expect(screen.queryByText('Missing')).not.toBeInTheDocument()
    expect(screen.getByText('Duplicated media')).toBeInTheDocument()
    expect(screen.getByText('101, 102')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /download report/i })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /download uploaded media ids/i })).toBeEnabled()
  })

  it('compares with a Trapper selection, starting from the saved criteria', async () => {
    const run = controlledValidation()
    render(<ValidationPage onBack={vi.fn()} />)
    await chooseSubjectSet()
    await userEvent.click(screen.getByRole('button', { name: /^run check$/i }))
    const { missing: _m, extra: _e, deployments: _d, expected: _x, ...alone } = REPORT
    run.send({ type: 'report', ...alone, compared: false })
    run.send({ type: 'done' })
    await run.finish()
    expect(mockedApi.validateSubjectSet).toHaveBeenLastCalledWith(expect.anything(), 128950, null, expect.any(Function), expect.any(AbortSignal))

    // Back to the choice of what to run: the comparison needs a Trapper selection first.
    await userEvent.click(screen.getAllByRole('button', { name: /^back$/i }).at(-1)!)
    expect(screen.getByText('Compare with Trapper')).toBeInTheDocument()
    expect(screen.getByText(/subject set checked — the comparison reuses what was found/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /^run comparison$/i })).toBeDisabled()
    expect(screen.queryByRole('button', { name: /test connection/i })).not.toBeInTheDocument()
    await userEvent.type(await screen.findByLabelText('Research project'), 'Doñana')
    await userEvent.click(await screen.findByRole('option', { name: 'DONA — Doñana' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Pick Main CP' }))
    await userEvent.click(await screen.findByRole('button', { name: /Pick R0033/ }))
    await screen.findByText(/\d+ of \d+ deployments selected/)
    expect(await screen.findByLabelText(/max\. gap within a sequence/i)).toHaveValue('300')

    const comparing = controlledValidation()
    await userEvent.click(screen.getByRole('button', { name: /^run comparison$/i }))
    expect(mockedApi.validateSubjectSet).toHaveBeenLastCalledWith(
      { username: '', password: '' }, 128950,
      { selection: expect.objectContaining({ collection: { pk: 33, name: 'R0033' } }), criteria: expect.objectContaining({ max_interval: 300 }) },
      expect.any(Function), expect.any(AbortSignal),
    )
    comparing.send({ type: 'trapper', total: 2 })
    comparing.send({ type: 'deployment', deployment_id: 'R0033-DONA_0001_A', images: 3, candidates: 3, sequences: 3, removed_middle: 0, selected: 3 })
    expect(screen.getByRole('progressbar', { name: 'Deployments fetched' })).toHaveAttribute('aria-valuenow', '50')

    comparing.send({ type: 'report', ...REPORT })
    comparing.send({ type: 'done' })
    await comparing.finish()
    expect(screen.getByText('Comparison completed')).toBeInTheDocument()
    expect(screen.getByText(/5 finding\(s\)/)).toBeInTheDocument()
    expect(screen.getByText('Missing media')).toBeInTheDocument()
    expect(screen.getByText('IMG_3.JPG')).toBeInTheDocument()
    expect(screen.getByText('Extra media')).toBeInTheDocument()
  })

  it('says when nothing is wrong', async () => {
    const run = controlledValidation()
    render(<ValidationPage onBack={vi.fn()} />)
    await chooseSubjectSet()
    await userEvent.click(screen.getByRole('button', { name: /^run check$/i }))
    run.send({ type: 'report', ...REPORT, compared: false, duplicated: [], unmatched: [], metadata_issues: [], missing: undefined, extra: undefined })
    run.send({ type: 'done' })
    await run.finish()
    expect(screen.getByText('Kittehs: no problems found.')).toBeInTheDocument()
  })

  it('shows why it failed', async () => {
    mockedApi.validateSubjectSet.mockRejectedValue(new Error("Could not find subject_set with id='128950'"))
    render(<ValidationPage onBack={vi.fn()} />)
    await chooseSubjectSet()
    await userEvent.click(screen.getByRole('button', { name: /^run check$/i }))
    expect((await screen.findAllByText(/Could not find subject_set/)).length).toBeGreaterThan(0)
    expect(screen.getByText('The validation was interrupted')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Retry' })).toBeEnabled()
  })
})
