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

/** The icons the pages draw in the last step of their path (24×24, stroked). */
export const TRAIL_ICONS = {
  menu: <><rect x="3" y="3" width="7" height="7" rx="1" /><rect x="14" y="3" width="7" height="7" rx="1" /><rect x="3" y="14" width="7" height="7" rx="1" /><rect x="14" y="14" width="7" height="7" rx="1" /></>,
  upload: <path d="M12 16V4M7 9l5-5 5 5M4 20h16" />,
  download: <path d="M12 4v12M7 11l5 5 5-5M4 20h16" />,
  utils: <path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L4 17l3 3 5.3-5.3a4 4 0 0 0 5.4-5.4l-2.5 2.5-2.5-2.5z" />,
  resume: <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>,
  setup: <><circle cx="12" cy="12" r="9" /><path d="m15.5 8.5-2 5-5 2 2-5z" /></>,
  metadata: <><path d="M20.6 13.4 13.4 20.6a2 2 0 0 1-2.8 0L3 13V3h10l7.6 7.6a2 2 0 0 1 0 2.8z" /><circle cx="7.5" cy="7.5" r="1" /></>,
  subjectSets: <><rect x="3" y="3" width="18" height="18" rx="2" /><circle cx="9" cy="9" r="2" /><path d="m21 15-3.1-3.1a2 2 0 0 0-2.8 0L6 21" /></>,
  validate: <><path d="M12 3 4 6v6c0 4.5 3.2 8 8 9 4.8-1 8-4.5 8-9V6z" /><path d="m9 12 2 2 4-4" /></>,
  subjects: <><circle cx="11" cy="11" r="7" /><path d="m21 21-4.3-4.3" /></>,
  settings: <><circle cx="12" cy="12" r="3" /><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1" /></>,
}
