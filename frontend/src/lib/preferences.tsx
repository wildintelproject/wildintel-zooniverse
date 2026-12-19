// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { createContext, useContext } from 'react'
import type { AppSettings, Mode } from '../types'

/** What the settings say that shapes the screens: which options are shown, and what the wizard chooses by itself. */
export interface Preferences {
  mode: Mode
  /** The Trapper research project the wizard picks, by its pk. */
  defaultResearchProject: number | null
  /** The Zooniverse project the wizard picks, by its id. */
  defaultZooniverseProject: number | null
  /** The workflow of that project the forms pick, by its id. */
  defaultZooniverseWorkflow: number | null
  /** Whether a Trapper account is saved, so its projects can be listed. */
  trapperConfigured: boolean
}

/** What the screens get: the preferences, and a way to read them again after changing one. */
export type PreferencesValue = Preferences & { reload?: () => void }

/** Without the settings (not read yet, or they failed) every option is shown, as it always was. */
export const SHOW_EVERYTHING: Preferences = {
  mode: 'expert', defaultResearchProject: null, defaultZooniverseProject: null, defaultZooniverseWorkflow: null, trapperConfigured: false,
}

/** Preferences for a test or a story: what is not said is as in SHOW_EVERYTHING. */
export const preferencesWith = (changes: Partial<Preferences>): Preferences => ({ ...SHOW_EVERYTHING, ...changes })

export function preferencesOf(settings: AppSettings): Preferences {
  return {
    mode: settings.GENERAL.mode,
    defaultResearchProject: settings.TRAPPER.default_research_project ?? null,
    defaultZooniverseProject: settings.ZOONIVERSE.default_project ?? null,
    defaultZooniverseWorkflow: settings.ZOONIVERSE.default_workflow ?? null,
    trapperConfigured: Boolean(settings.TRAPPER.base_url && settings.TRAPPER.user_name && settings.TRAPPER.has_password),
  }
}

export const PreferencesContext = createContext<PreferencesValue>(SHOW_EVERYTHING)

export const usePreferences = (): PreferencesValue => useContext(PreferencesContext)

/** Whether the options for experts are shown. */
export const useExpert = (): boolean => usePreferences().mode === 'expert'
