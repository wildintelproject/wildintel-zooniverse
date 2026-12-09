// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { useCallback, useEffect, useMemo, useState } from 'react'
import Navbar from './components/Navbar'
import { TrailProvider } from './components/Trail'
import Footer from './components/Footer'
import ResumeSessionsPage from './pages/ResumeSessionsPage'
import SettingsPage from './pages/SettingsPage'
import SetupWizardPage from './pages/SetupWizardPage'
import { PreferencesContext, SHOW_EVERYTHING, preferencesOf } from './lib/preferences'
import type { Preferences } from './lib/preferences'
import WelcomePage from './pages/WelcomePage'
import WizardPage from './pages/WizardPage'
import { ACCESS_REFUSED, api } from './api'
import { OPEN_SETTINGS_EVENT } from './components/ErrorText'
import type { SessionSummary } from './types'

export default function App() {
  const [currentVersion, setCurrentVersion] = useState<string | null>(null)
  const [backendDown, setBackendDown] = useState(false)
  // The API refused this page: the app did not open it, or has been started again since.
  const [accessRefused, setAccessRefused] = useState(false)
  useEffect(() => {
    const refused = () => setAccessRefused(true)
    window.addEventListener(ACCESS_REFUSED, refused)
    return () => window.removeEventListener(ACCESS_REFUSED, refused)
  }, [])
  const [started, setStarted] = useState(false)
  // Runs an earlier visit left unfinished (see the backend's
  // services.session_store) — offered ahead of the welcome page. null while
  // still loading, so nothing flashes before the check completes.
  const [unfinishedSessions, setUnfinishedSessions] = useState<SessionSummary[] | null>(null)
  const [resumeSession, setResumeSession] = useState<SessionSummary | null>(null)
  // The settings page is shown over the rest, which stays mounted (just
  // hidden) — so a wizard run, or an upload in progress, isn't lost.
  const [settingsOpen, setSettingsOpen] = useState(false)
  // Whether the wizard has something under way — leaving it asks first.
  const [wizardBusy, setWizardBusy] = useState(false)
  // Whether the welcome page is turned off (GENERAL.show_welcome); null until the settings have been read.
  const [welcomeOff, setWelcomeOff] = useState<boolean | null>(null)
  // No account saved at all: the app has not been set up yet, and opens on the initial setup (until it is done or skipped).
  const [needsSetup, setNeedsSetup] = useState(false)
  const [setupSkipped, setSetupSkipped] = useState(false)
  // What the settings say that shapes the screens (mode, default projects), read with them.
  const [preferences, setPreferences] = useState<Preferences>(SHOW_EVERYTHING)
  // Read again after one is changed from the header.
  const reloadPreferences = useCallback(() => {
    api.getSettings().then((s) => setPreferences(preferencesOf(s))).catch(() => {})
  }, [])
  const preferencesValue = useMemo(() => ({ ...preferences, reload: reloadPreferences }), [preferences, reloadPreferences])
  // Counts the returns to the first page: each one starts a clean wizard.
  const [run, setRun] = useState(0)

  // Read again on closing the settings, and on going back to the first page:
  // the option may have been changed there, or ticked on the welcome page.
  useEffect(() => {
    if (settingsOpen) return
    api.getSettings()
      .then((s) => {
        setWelcomeOff(s.GENERAL.show_welcome === false)
        setPreferences(preferencesOf(s))
        const trapper = Boolean(s.TRAPPER.base_url && s.TRAPPER.user_name && s.TRAPPER.has_password)
        setNeedsSetup(!trapper && !(s.ZOONIVERSE.user_name && s.ZOONIVERSE.has_password))
      })
      .catch(() => { setWelcomeOff(false); setPreferences(SHOW_EVERYTHING); setNeedsSetup(false) })
  }, [settingsOpen, run])

  useEffect(() => {
    let cancelled = false
    async function ping() {
      const ok = await api.checkHealth()
      if (!cancelled) setBackendDown(!ok)
    }
    ping()
    const interval = setInterval(ping, 10_000)
    return () => { cancelled = true; clearInterval(interval) }
  }, [])

  useEffect(() => {
    const open = () => setSettingsOpen(true)
    window.addEventListener(OPEN_SETTINGS_EVENT, open)
    return () => window.removeEventListener(OPEN_SETTINGS_EVENT, open)
  }, [])

  useEffect(() => {
    api.checkVersion()
      .then((v) => setCurrentVersion(v.current === 'dev' ? null : v.current))
      .catch(() => {})
  }, [])

  useEffect(() => {
    api.listSessions()
      .then((sessions) => setUnfinishedSessions(sessions))
      .catch(() => setUnfinishedSessions([]))
  }, [])

  // The app's name: back to the first page — the unfinished runs, if any,
  // otherwise the welcome. Leaving a wizard that's under way asks first;
  // what it saved can be resumed from the first page.
  function handleHome() {
    if (started && wizardBusy && !window.confirm('Leave this task and go to the first page? What is already saved can be resumed from there.')) return
    setSettingsOpen(false)
    setStarted(false)
    setResumeSession(null)
    setWizardBusy(false)
    setRun((r) => r + 1)
    // Without the welcome page the wizard would show at once: wait for the list.
    if (welcomeOff) setUnfinishedSessions(null)
    api.listSessions().then(setUnfinishedSessions).catch(() => setUnfinishedSessions([]))
  }

  // The path's first step: back to the task menu. Leaving a run under way asks first, as the first page does.
  function handleMenu() {
    if (!started) { handleHome(); return }
    if (wizardBusy && !window.confirm('Leave this task and go to the menu? What is already saved can be resumed from the first page.')) return
    setSettingsOpen(false)
    setResumeSession(null)
    setWizardBusy(false)
    setRun((r) => r + 1)
  }

  const showResumeScreen = !started && unfinishedSessions !== null && unfinishedSessions.length > 0

  // With the welcome page turned off the app opens on the wizard itself (after
  // the unfinished runs, if any). It counts as started from then on, so turning
  // the page on again doesn't take away a run under way.
  const skipWelcome = !started && welcomeOff === true && unfinishedSessions !== null && !showResumeScreen
  useEffect(() => {
    if (skipWelcome) setStarted(true)
  }, [skipWelcome])

  return (
    <TrailProvider onMenu={handleMenu}>
    <PreferencesContext.Provider value={preferencesValue}>
    <div className="min-h-screen flex flex-col bg-zinc-50 dark:bg-zinc-950 text-zinc-900 dark:text-zinc-100">
      <Navbar version={currentVersion} settingsOpen={settingsOpen} onOpenSettings={() => setSettingsOpen(true)} onHome={handleHome} onMenu={handleMenu} />
      {accessRefused && (
        <div role="alert" className="bg-red-50 dark:bg-red-950 border-b border-red-200 dark:border-red-800 text-red-700 dark:text-red-300 text-sm text-center py-2">
          This page was not opened by the app. Close it and open the app again, or open the address it printed when it started.
        </div>
      )}
      {backendDown && (
        <div className="bg-red-50 dark:bg-red-950 border-b border-red-200 dark:border-red-800 text-red-700 dark:text-red-300 text-sm text-center py-2">
          Backend not reachable — is the server running?
        </div>
      )}
      <main className="flex-1">
        {settingsOpen && <SettingsPage onClose={() => setSettingsOpen(false)} />}
        <div className={settingsOpen ? 'hidden' : ''}>
          {needsSetup && !setupSkipped && !started
            ? <SetupWizardPage onDone={() => setNeedsSetup(false)} onSkip={() => setSetupSkipped(true)} />
            : started
            ? <WizardPage key={run} resumeSession={resumeSession ?? undefined} onProgressChange={setWizardBusy} />
            : showResumeScreen
              ? (
                <ResumeSessionsPage
                  sessions={unfinishedSessions!}
                  onResume={(session) => { setResumeSession(session); setStarted(true) }}
                  onDiscarded={(taskId) => setUnfinishedSessions((s) => (s ?? []).filter((x) => x.task_id !== taskId))}
                  onSkip={() => setUnfinishedSessions([])}
                />
              )
              : welcomeOff === false ? <WelcomePage onStart={() => setStarted(true)} /> : null}
        </div>
      </main>
      <Footer />
    </div>
    </PreferencesContext.Provider>
    </TrailProvider>
  )
}
