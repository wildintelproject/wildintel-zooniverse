// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { afterEach, describe, expect, it, vi } from 'vitest'
import { ACCESS_REFUSED, ApiError, api } from './api'

function answers(status: number, type: string, detail: string) {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify({ type, title: 'T', status, detail }), { status })))
}

describe('errors of the API', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('carries the detail as its message and says its kind', async () => {
    answers(502, 'https://x/errors/#trapper-unreachable', 'Could not connect.')
    const error = await api.getSettings().catch((e: unknown) => e) as ApiError
    expect([error.message, error.kind, error.status]).toEqual(['Could not connect.', 'trapper-unreachable', 502])
  })

  it('tells the page it was refused by the kind, not by any 401', async () => {
    const refused = vi.fn()
    window.addEventListener(ACCESS_REFUSED, refused)
    answers(401, 'https://x/errors/#trapper-not-authorized', 'Incorrect password.')
    await api.getSettings().catch(() => {})
    expect(refused).not.toHaveBeenCalled()
    answers(401, 'https://x/errors/#not-opened-by-the-app', 'Not opened by the app.')
    await api.getSettings().catch(() => {})
    expect(refused).toHaveBeenCalled()
    window.removeEventListener(ACCESS_REFUSED, refused)
  })
})
