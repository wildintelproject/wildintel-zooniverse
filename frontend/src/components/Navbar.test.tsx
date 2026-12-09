// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import Navbar, { DOCS_URL } from './Navbar'
import { TrailProvider, usePageTrail } from './Trail'

describe('Navbar', () => {
  it('links to the documentation in a new tab, left of the settings button', () => {
    render(<Navbar version="1.2.3" settingsOpen={false} onOpenSettings={vi.fn()} />)
    const help = screen.getByRole('link', { name: /help/i })
    expect(help).toHaveAttribute('href', 'https://wildintelproject.github.io/wildintel-zooniverse/')
    expect(help).toHaveAttribute('target', '_blank')
    expect(DOCS_URL).toBe(help.getAttribute('href'))
    const settings = screen.getByRole('button', { name: 'Settings' })
    expect(help.compareDocumentPosition(settings) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
  })

  it('opens the settings', async () => {
    const onOpenSettings = vi.fn()
    render(<Navbar version={null} settingsOpen={false} onOpenSettings={onOpenSettings} />)
    await userEvent.click(screen.getByRole('button', { name: 'Settings' }))
    expect(onOpenSettings).toHaveBeenCalled()
  })

  it('goes back to the first page when the app’s logo is clicked', async () => {
    const onHome = vi.fn()
    render(<Navbar version="1.2.3" settingsOpen={false} onOpenSettings={vi.fn()} onHome={onHome} />)
    await userEvent.click(screen.getByRole('button', { name: 'Back to the first page' }))
    expect(onHome).toHaveBeenCalledTimes(1)
  })

  it('offers the interface in English, the only language for now', async () => {
    render(<Navbar version={null} settingsOpen={false} onOpenSettings={vi.fn()} />)
    await userEvent.click(screen.getByRole('button', { name: 'Language' }))
    expect(screen.getAllByRole('option').map((o) => o.textContent)).toEqual(['✓ English'])
  })

  it('says where the page is, with Menu going back', async () => {
    const onMenu = vi.fn()
    render(<Navbar version={null} settingsOpen onOpenSettings={vi.fn()} onMenu={onMenu} />)
    const trail = screen.getByRole('navigation', { name: 'You are here' })
    expect(trail).toHaveTextContent('Menu›Settings')
    await userEvent.click(screen.getByRole('button', { name: 'Menu' }))
    expect(onMenu).toHaveBeenCalled()
  })

  it('shows no path when the page says none, as the welcome page', () => {
    render(<TrailProvider><Navbar version="1.2.3" settingsOpen={false} onOpenSettings={vi.fn()} /></TrailProvider>)
    expect(screen.queryByRole('navigation', { name: 'You are here' })).not.toBeInTheDocument()
    expect(screen.getByText('WildINTEL Zooniverse')).toBeInTheDocument()
  })

})
