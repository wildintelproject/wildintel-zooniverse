// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { describe, expect, it } from 'vitest'
import { preferencesOf } from './preferences'
import type { AppSettings } from '../types'

describe('preferencesOf', () => {
  it('reads as no default what the backend leaves out of the settings (#195)', () => {
    // the answer leaves out a key with no value (response_model_exclude_unset), it does not send it as null
    const settings = {
      GENERAL: { mode: 'normal', log_level: 'INFO', show_welcome: true, log_file: 'x.log' },
      TRAPPER: { has_password: false },
      ZOONIVERSE: { has_password: false },
    } as unknown as AppSettings
    expect(preferencesOf(settings)).toMatchObject({
      defaultResearchProject: null, defaultZooniverseProject: null, defaultZooniverseWorkflow: null, trapperConfigured: false,
    })
  })
})
