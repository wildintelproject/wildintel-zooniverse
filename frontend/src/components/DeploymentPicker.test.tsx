// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { PreferencesContext, preferencesWith } from '../lib/preferences'
import { describe, expect, it, vi } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import DeploymentPicker from './DeploymentPicker'

const ITEMS = [
  { key: 'a', id: 'R0033-DONA_0001', images: 1200, location: 'North trail' },
  { key: 'b', id: 'R0033-DONA_0002', images: 800, note: '3 not public' },
]

describe('DeploymentPicker', () => {
  it('says how many are chosen, and lets the list change that', async () => {
    const onChange = vi.fn()
    render(<DeploymentPicker items={ITEMS} chosen={new Set(['a', 'b'])} onChange={onChange} emptyMessage="None." />)
    expect(screen.getByText('2 of 2 deployments selected')).toBeInTheDocument()
    expect(screen.getByText(/2[.,]?000 images/)).toBeInTheDocument()

    expect(screen.getByText('3 not public')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('checkbox', { name: 'R0033-DONA_0002' }))
    expect(onChange).toHaveBeenLastCalledWith(new Set(['a']))
    await userEvent.click(screen.getByRole('checkbox', { name: /select (all|none)/i }))
    expect(onChange).toHaveBeenLastCalledWith(new Set())
  })

  it('filters by id or location, and asks for at least one', async () => {
    render(<DeploymentPicker items={ITEMS} chosen={new Set()} onChange={vi.fn()} emptyMessage="None." />)
    expect(screen.getByText('Choose at least one deployment.')).toBeInTheDocument()
    await userEvent.type(screen.getByLabelText('Filter deployments'), 'north')
    expect(screen.getByRole('checkbox', { name: 'R0033-DONA_0001' })).toBeInTheDocument()
    expect(screen.queryByRole('checkbox', { name: 'R0033-DONA_0002' })).not.toBeInTheDocument()
  })

  it('sorts by a column, and shows the deployments as labels that pick the same', async () => {
    const onChange = vi.fn()
    render(<DeploymentPicker items={ITEMS} chosen={new Set(['a', 'b'])} onChange={onChange} emptyMessage="None." />)
    const ids = () => within(screen.getByRole('table', { name: 'Deployments' })).getAllByRole('row').slice(1).map((r) => r.textContent?.slice(0, 15))
    expect(ids()).toEqual(['R0033-DONA_0001', 'R0033-DONA_0002'])
    await userEvent.click(screen.getByRole('button', { name: 'Sort by Images' }))
    expect(ids()).toEqual(['R0033-DONA_0002', 'R0033-DONA_0001']) // fewest images first

    await userEvent.click(screen.getByRole('button', { name: 'Show the deployments as labels' }))
    await userEvent.click(screen.getByRole('button', { name: 'Let go of R0033-DONA_0001' }))
    expect(onChange).toHaveBeenLastCalledWith(new Set(['b']))
  })

  it('says when there is nothing to choose from, or why not', () => {
    const { rerender } = render(<DeploymentPicker items={[]} chosen={new Set()} onChange={vi.fn()} emptyMessage="None of them." />)
    expect(screen.getByText('None of them.')).toBeInTheDocument()
    rerender(<DeploymentPicker items={[]} chosen={new Set()} onChange={vi.fn()} emptyMessage="None." error="Boom" />)
    expect(screen.getByText('Boom')).toBeInTheDocument()
  })

  it('is not shown in normal mode: every deployment is used', () => {
    const normal = preferencesWith({ mode: 'normal' })
    const { rerender } = render(
      <PreferencesContext.Provider value={normal}>
        <DeploymentPicker items={ITEMS} chosen={new Set(['a', 'b'])} onChange={vi.fn()} emptyMessage="None." />
      </PreferencesContext.Provider>,
    )
    expect(screen.queryByText(/deployments selected/)).not.toBeInTheDocument()
    expect(screen.queryByText('Deployments')).not.toBeInTheDocument()
    // but what goes wrong is still said
    rerender(
      <PreferencesContext.Provider value={normal}>
        <DeploymentPicker items={[]} chosen={new Set()} onChange={vi.fn()} emptyMessage="None of them." />
      </PreferencesContext.Provider>,
    )
    expect(screen.getByText('None of them.')).toBeInTheDocument()
  })
})
