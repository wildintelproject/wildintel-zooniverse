// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import UtilsPage from './UtilsPage'

describe('UtilsPage', () => {
  it('lists the utilities as cards, Initial setup first and Reports not among them', () => {
    render(<UtilsPage onBack={vi.fn()} />)
    const cards = screen.getAllByRole('button').filter((b) => b.querySelector('strong'))
    expect(cards.map((c) => within(c).getByText(/./, { selector: 'strong' }).textContent)).toEqual([
      'Initial setup', 'Update metadata', 'Download subject sets', 'Validation & audit', 'Subjects',
    ])
    expect(cards[0].parentElement).toHaveClass('lg:grid-cols-3')
  })

  it('goes back with its button', async () => {
    const onBack = vi.fn()
    render(<UtilsPage onBack={onBack} />)
    await userEvent.click(screen.getByRole('button', { name: 'Back' }))
    expect(onBack).toHaveBeenCalled()
  })
})
