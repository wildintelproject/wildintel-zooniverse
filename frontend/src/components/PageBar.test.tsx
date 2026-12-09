// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { PageTitle } from './PageBar'

describe('PageTitle', () => {
  it('has the title, what it says under it, its buttons and a line under all', () => {
    render(<PageTitle title="Utilities" description="Maintenance" actions={<button type="button">Check</button>} />)

    const title = screen.getByRole('heading', { level: 1, name: 'Utilities' })
    expect(title).toHaveClass('text-[22px]', 'font-semibold')
    expect(title.nextElementSibling).toHaveTextContent('Maintenance')
    expect(title.closest('header')).toHaveClass('border-b', 'pb-4', 'mb-6')
    expect(screen.getByRole('group', { name: 'Page actions' })).toContainElement(screen.getByRole('button', { name: 'Check' }))
  })

  it('has no group of actions when there are none', () => {
    render(<PageTitle title="Utilities" />)
    expect(screen.queryByRole('group')).not.toBeInTheDocument()
  })
})
