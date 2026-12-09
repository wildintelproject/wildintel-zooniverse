// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'

/** A step of the path from the menu to the page: pressable unless it is the last one. */
export interface TrailStep {
  label: string
  onClick?: () => void
  /** The paths of an icon, drawn before the label when the step is the last one. */
  icon?: ReactNode
}

interface Trail {
  steps: TrailStep[]
}

interface Value {
  trail: Trail | null
  setTrail: (trail: Trail | null) => void
  /** Goes back to the task menu, the first step of every path. */
  onMenu?: () => void
}

const TrailContext = createContext<Value>({ trail: null, setTrail: () => {} })

/** Holds the path of the page that is shown, which the header of the application says. */
export function TrailProvider({ children, onMenu }: { children: ReactNode; onMenu?: () => void }) {
  const [trail, setTrail] = useState<Trail | null>(null)
  const value = useMemo(() => ({ trail, setTrail, onMenu }), [trail, onMenu])
  return <TrailContext.Provider value={value}>{children}</TrailContext.Provider>
}

/** The path of the page that is shown, for the header. */
export function useCurrentTrail(): Trail | null {
  return useContext(TrailContext).trail
}

/** A page says where it is: from the home screen to itself; `null` when it is not the one that is shown. The path is cleared when the page goes away. */
export function useTrail(steps: TrailStep[] | null) {
  const { setTrail } = useContext(TrailContext)
  const key = steps ? steps.map(s => s.label).join('›') : ''
  // The functions change at every render; the labels say when the path is another one.
  const latest = useMemo(() => (steps ? { steps } : null), [key]) // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!latest) return
    setTrail(latest)
    return () => setTrail(null)
  }, [latest, setTrail])
}

/** The path of a page that hangs from the menu, or from a section that hangs from it: Menu › parents › the page. */
export function usePageTrail(page: { title: string; parents?: string[]; icon?: ReactNode; active?: boolean }) {
  const { onMenu } = useContext(TrailContext)
  const steps: TrailStep[] | null = page.active === false ? null : [
    { label: 'Menu', onClick: onMenu },
    ...(page.parents ?? []).map(label => ({ label })),
    { label: page.title, icon: page.icon },
  ]
  useTrail(steps)
}

/** The icon of each task and utility — the same glyphs as wildintel-uploader's (MENU_ICONS, UTIL_ICONS), drawn in
 * its card and in the last step of the path of its page (24×24, stroked). */
export const TRAIL_ICONS = {
  menu: <><rect x="3" y="3" width="7" height="7" rx="1" /><rect x="14" y="3" width="7" height="7" rx="1" /><rect x="3" y="14" width="7" height="7" rx="1" /><rect x="14" y="14" width="7" height="7" rx="1" /></>,
  upload: <><path d="M20 16.2A4.5 4.5 0 0 0 17.5 8h-1.8A7 7 0 1 0 4 14.9" /><path d="M12 12v9M8 16l4-4 4 4" /></>,
  download: <><path d="M20 16.2A4.5 4.5 0 0 0 17.5 8h-1.8A7 7 0 1 0 4 14.9" /><path d="M12 12v9M8 17l4 4 4-4" /></>,
  utils: <path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z" />,
  resume: <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>,
  setup: <path d="M12 2l2.4 6.600L21 11l-6.600 2.400L12 20l-2.400-6.600L3 11l6.600-2.400z" />,
  metadata: <><path d="M20.6 13.4 13.4 20.6a2 2 0 0 1-2.8 0L3 13V3h10l7.6 7.6a2 2 0 0 1 0 2.8z" /><circle cx="7.5" cy="7.5" r="1" /></>,
  subjectSets: <><rect x="3" y="3" width="18" height="18" rx="2" /><circle cx="9" cy="9" r="2" /><path d="m21 15-3.1-3.1a2 2 0 0 0-2.8 0L6 21" /></>,
  validate: <><path d="M12 3 4 6v6c0 4.5 3.2 8 8 9 4.8-1 8-4.5 8-9V6z" /><path d="m9 12 2 2 4-4" /></>,
  subjects: <><circle cx="11" cy="11" r="7" /><path d="m21 21-4.3-4.3" /></>,
  trapper: <><circle cx="12" cy="12" r="10" /><path d="M2 12h20" /><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z" /></>,
  camtrapdp: <><path d="M11 21.73a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73z" /><path d="M12 22V12" /><path d="m3.3 7 8.7 5 8.7-5" /><path d="m7.5 4.27 9 5.15" /></>,
  sequences: <><path d="m12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83Z" /><path d="m22 17.65-9.17 4.16a2 2 0 0 1-1.66 0L2 17.65" /><path d="m22 12.65-9.17 4.16a2 2 0 0 1-1.66 0L2 12.65" /></>,
  settings: <><circle cx="12" cy="12" r="3" /><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1" /></>,
}
