import { PreferencesContext, preferencesWith } from '../lib/preferences'
import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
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
    expect(screen.getByText(`${(2000).toLocaleString()} images included`)).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: 'Change selection' }))
    expect(screen.getByText('3 not public')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('checkbox', { name: 'R0033-DONA_0002' }))
    expect(onChange).toHaveBeenLastCalledWith(new Set(['a']))
    await userEvent.click(screen.getByRole('checkbox', { name: /select all/i }))
    expect(onChange).toHaveBeenLastCalledWith(new Set())
  })

  it('filters by id or location, and asks for at least one', async () => {
    render(<DeploymentPicker items={ITEMS} chosen={new Set()} onChange={vi.fn()} emptyMessage="None." />)
    expect(screen.getByText('Choose at least one deployment.')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Change selection' }))
    await userEvent.type(screen.getByLabelText('Filter deployments'), 'north')
    expect(screen.getByRole('checkbox', { name: 'R0033-DONA_0001' })).toBeInTheDocument()
    expect(screen.queryByRole('checkbox', { name: 'R0033-DONA_0002' })).not.toBeInTheDocument()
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
