// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { act, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { PreferencesContext, preferencesWith } from '../lib/preferences'
import { api } from '../api'
import ZooniverseDestinationForm, { defaultSubjectSetName } from './ZooniverseDestinationForm'
import { DESTINATION, SELECTION, SUBJECT_SETS, ZOONIVERSE_PROJECTS } from '../test/fixtures'

vi.mock('../api', () => ({
  api: {
    zooniverseProjects: vi.fn(),
    zooniverseSubjectSets: vi.fn(),
    zooniverseGetConfig: vi.fn(),
  },
}))

const mockedApi = vi.mocked(api)

beforeEach(() => {
  vi.clearAllMocks()
  mockedApi.zooniverseGetConfig.mockResolvedValue({ user_name: 'wildintel', has_password: true })
  mockedApi.zooniverseProjects.mockResolvedValue({ results: ZOONIVERSE_PROJECTS })
  mockedApi.zooniverseSubjectSets.mockResolvedValue({ results: SUBJECT_SETS })
})

async function chooseProject() {
  await userEvent.click(await screen.findByRole('button', { name: 'Pick European Camera Trap Project' }))
}

describe('ZooniverseDestinationForm', () => {
  it("names the subject set as wildintel-tools does", () => {
    expect(defaultSubjectSetName(SELECTION, new Date(2026, 8, 25))).toBe('Doñana_2_R0033_33_2026-09')
  })

  it('reports the destination once a project is chosen, with the default name', async () => {
    const onChange = vi.fn()
    render(<ZooniverseDestinationForm selection={SELECTION} onDestinationChange={onChange} />)
    expect(onChange).toHaveBeenLastCalledWith(null)

    await chooseProject()

    // The saved account: no credentials asked, none sent.
    expect(screen.queryByLabelText('Username')).not.toBeInTheDocument()
    expect(mockedApi.zooniverseProjects).toHaveBeenCalledWith({ username: '', password: '' })
    expect(mockedApi.zooniverseSubjectSets).toHaveBeenCalledWith({ username: '', password: '' }, 30567)
    expect(onChange).toHaveBeenLastCalledWith({
      project: { id: 30567, name: 'European Camera Trap Project', slug: 'wildintel/european-camera-trap-project' },
      subject_set_name: defaultSubjectSetName(SELECTION),
    })
    expect(await screen.findByText(/A new subject set will be created/)).toBeInTheDocument()
  })

  it('has no name to choose in normal mode: the app builds it, and the note says it', async () => {
    const onChange = vi.fn()
    render(
      <PreferencesContext.Provider value={preferencesWith({ mode: 'normal' })}>
        <ZooniverseDestinationForm selection={SELECTION} onDestinationChange={onChange} />
      </PreferencesContext.Provider>,
    )
    await chooseProject()
    expect(screen.queryByLabelText('Subject set name')).not.toBeInTheDocument()
    expect(await screen.findByText(defaultSubjectSetName(SELECTION))).toBeInTheDocument()
    expect(onChange).toHaveBeenLastCalledWith(expect.objectContaining({ subject_set_name: defaultSubjectSetName(SELECTION) }))
  })

  it('says when the subject set already exists and will get the images', async () => {
    render(<ZooniverseDestinationForm selection={SELECTION} onDestinationChange={vi.fn()} />)
    await chooseProject()
    await userEvent.clear(screen.getByLabelText('Subject set name'))
    await userEvent.type(screen.getByLabelText('Subject set name'), 'Kittehs')
    expect(await screen.findByText(/already exists \(30 subjects\) — the images will be added to it/)).toBeInTheDocument()
  })

  it('can pick one of the project\'s existing subject sets, searching them', async () => {
    const onChange = vi.fn()
    render(<ZooniverseDestinationForm selection={SELECTION} onDestinationChange={onChange} />)
    await chooseProject()
    await userEvent.click(screen.getByRole('radio', { name: 'Existing subject set' }))
    expect(screen.queryByLabelText('Subject set name')).not.toBeInTheDocument()
    expect(onChange).toHaveBeenLastCalledWith(null)
    expect(screen.getByText('Choose a subject set.')).toBeInTheDocument()

    // labels by default, searched with the table's own box
    expect(screen.getByRole('button', { name: 'Pick Kittehs' })).toBeInTheDocument()
    await userEvent.type(screen.getByLabelText('Search subject sets'), 'kit')
    expect(screen.queryByRole('button', { name: 'Pick Doñana_2_R0033_33_2026-03' })).not.toBeInTheDocument()
    await userEvent.clear(screen.getByLabelText('Search subject sets'))
    await userEvent.type(screen.getByLabelText('Search subject sets'), '134791')
    await userEvent.click(screen.getByRole('button', { name: 'Pick Doñana_2_R0033_33_2026-03' }))

    expect(screen.getByRole('button', { name: 'Let go of Doñana_2_R0033_33_2026-03' })).toBeInTheDocument()
    expect(screen.getByText(/will be added to/)).toHaveTextContent(/Doñana_2_R0033_33_2026-03 \(86\D?878 subjects\)/)
    expect(onChange).toHaveBeenLastCalledWith({
      project: { id: 30567, name: 'European Camera Trap Project', slug: 'wildintel/european-camera-trap-project' },
      subject_set_name: 'Doñana_2_R0033_33_2026-03',
    })

    // Back to a new one: its own name again.
    await userEvent.click(screen.getByRole('radio', { name: 'New subject set' }))
    expect(onChange).toHaveBeenLastCalledWith(expect.objectContaining({ subject_set_name: defaultSubjectSetName(SELECTION) }))
  })

  it('has no destination while the name is blank', async () => {
    const onChange = vi.fn()
    render(<ZooniverseDestinationForm selection={SELECTION} onDestinationChange={onChange} />)
    await chooseProject()
    await userEvent.clear(screen.getByLabelText('Subject set name'))
    expect(onChange).toHaveBeenLastCalledWith(null)
    expect(screen.getByText('Give the subject set a name.')).toBeInTheDocument()
  })

  it('chooses a saved destination again once the projects load', async () => {
    const onChange = vi.fn()
    render(<ZooniverseDestinationForm selection={SELECTION} initial={DESTINATION} onDestinationChange={onChange} />)

    await waitFor(() => expect(onChange).toHaveBeenLastCalledWith(DESTINATION))
    expect(await screen.findByText(/already exists \(86\D?878 subjects\)/)).toBeInTheDocument()
  })

  it('shows a spinner while the projects load', async () => {
    let resolve: (v: { results: typeof ZOONIVERSE_PROJECTS }) => void = () => {}
    mockedApi.zooniverseProjects.mockReturnValue(new Promise((r) => { resolve = r }))
    render(<ZooniverseDestinationForm selection={SELECTION} onDestinationChange={vi.fn()} />)

    expect(screen.queryByRole('button', { name: /^Pick / })).not.toBeInTheDocument()
    expect(screen.getByRole('status', { name: 'Loading' })).toBeInTheDocument()
    await act(async () => resolve({ results: ZOONIVERSE_PROJECTS }))
    expect(await screen.findByRole('button', { name: 'Pick European Camera Trap Project' })).toBeInTheDocument()
    expect(screen.queryByRole('status', { name: 'Loading' })).not.toBeInTheDocument()
  })

  it('shows why the projects could not be loaded', async () => {
    mockedApi.zooniverseProjects.mockRejectedValue(new Error('Missing Zooniverse username — save it in the configuration first.'))
    render(<ZooniverseDestinationForm selection={SELECTION} onDestinationChange={vi.fn()} />)
    expect(await screen.findByText(/Missing Zooniverse username/)).toBeInTheDocument()
  })

  it('chooses the default project by itself, unless a destination was saved', async () => {
    const onChange = vi.fn()
    const prefs = preferencesWith({ mode: 'normal', defaultZooniverseProject: 12188 })
    const { unmount } = render(
      <PreferencesContext.Provider value={prefs}>
        <ZooniverseDestinationForm selection={SELECTION} onDestinationChange={onChange} />
      </PreferencesContext.Provider>,
    )
    await waitFor(() => expect(onChange).toHaveBeenLastCalledWith(expect.objectContaining({ project: expect.objectContaining({ id: 12188 }) })))
    unmount()

    render(
      <PreferencesContext.Provider value={prefs}>
        <ZooniverseDestinationForm selection={SELECTION} initial={DESTINATION} onDestinationChange={onChange} />
      </PreferencesContext.Provider>,
    )
    await waitFor(() => expect(onChange).toHaveBeenLastCalledWith(expect.objectContaining({ project: expect.objectContaining({ id: DESTINATION.project.id }) })))
  })

  it('verifies the project, counts its subject sets and links to its Lab', async () => {
    render(<ZooniverseDestinationForm selection={SELECTION} onDestinationChange={vi.fn()} />)
    expect(screen.queryByText(/Zooniverse account/)).not.toBeInTheDocument()
    expect(screen.queryByText('Verified access')).not.toBeInTheDocument()

    await chooseProject()
    expect(await screen.findByText('Verified access')).toBeInTheDocument()
    expect(screen.getByText(`#${ZOONIVERSE_PROJECTS[0].id}`)).toBeInTheDocument()
    expect(await screen.findByText(`${SUBJECT_SETS.length}`)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /open in zooniverse lab/i })).toHaveAttribute('href', `https://www.zooniverse.org/lab/${ZOONIVERSE_PROJECTS[0].id}`)
    expect(await screen.findByText(/Available · Will create new set/)).toBeInTheDocument()
  })

  it('says how many subjects the set will hold, once the Filters step has counted them', async () => {
    render(<ZooniverseDestinationForm selection={SELECTION} onDestinationChange={vi.fn()} expectedImages={9658} />)
    await chooseProject()
    expect(await screen.findAllByText(/9[.,]?658 subjects/)).not.toHaveLength(0)
  })
})
