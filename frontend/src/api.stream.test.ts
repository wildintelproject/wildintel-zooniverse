// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError, api } from './api'

function streams(...lines: object[]) {
  const body = lines.map((l) => JSON.stringify(l) + '\n').join('')
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(body, { status: 200 })))
}

describe('the upload stream', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('delivers the line that says the report, which comes after done', async () => {
    streams({ type: 'start' }, { type: 'done', uploaded: 1 }, { type: 'report', report_id: '20261209-101500_upload' })
    const types: string[] = []
    await api.uploadDryRun('task-1', (e) => types.push(e.type))
    expect(types).toEqual(['start', 'done', 'report'])
  })

  it('is not undone by a failure after done', async () => {
    streams({ type: 'start' }, { type: 'done', uploaded: 1 }, { type: 'error', detail: 'could not save the report' })
    await expect(api.uploadDryRun('task-1', () => {})).resolves.toBeUndefined()
  })

  it('rejects an error before done, and a stream that ends without it', async () => {
    streams({ type: 'start' }, { type: 'error', detail: 'Zooniverse said no' })
    await expect(api.uploadDryRun('task-1', () => {})).rejects.toBeInstanceOf(ApiError)
    streams({ type: 'start' })
    await expect(api.uploadDryRun('task-1', () => {})).rejects.toThrow()
  })
})
