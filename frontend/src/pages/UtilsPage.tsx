// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { useEffect, useState, type ReactNode } from 'react'
import { PageTitle } from '../components/PageBar'
import BackButton from '../components/BackButton'
import { UtilityCard } from '../components/TaskCard'
import { TRAIL_ICONS, usePageTrail } from '../components/Trail'
import DownloadSubjectSetsPage from './DownloadSubjectSetsPage'
import UpdateMetadataPage from './UpdateMetadataPage'
import SubjectsPage from './SubjectsPage'
import ValidationPage from './ValidationPage'
import SetupWizardPage from './SetupWizardPage'

export type Util = 'update-metadata' | 'download-subject-sets' | 'validate' | 'subjects' | 'setup'

/** The utilities, Initial setup first. */
const UTILITIES: { value: Util; title: string; description: string; icon: ReactNode }[] = [
  {
    value: 'setup', title: 'Initial setup', icon: TRAIL_ICONS.setup,
    description: 'A guide to set the application up: the Trapper and Zooniverse accounts, the way of working and the default projects.',
  },
  {
    value: 'update-metadata', title: 'Update metadata', icon: TRAIL_ICONS.metadata,
    description: "Rewrite the metadata of a subject set's subjects from Trapper — e.g. for subjects uploaded by older tools.",
  },
  {
    value: 'download-subject-sets', title: 'Download subject sets', icon: TRAIL_ICONS.subjectSets,
    description: 'Download the images of one or more Zooniverse subject sets to this computer.',
  },
  {
    value: 'validate', title: 'Validation & audit', icon: TRAIL_ICONS.validate,
    description: 'Check a subject set against its Trapper collection: missing, extra, duplicated or untraceable images, and their metadata.',
  },
  {
    value: 'subjects', title: 'Subjects', icon: TRAIL_ICONS.subjects,
    description: "Look Zooniverse subjects up by id, or browse a subject set's: their image, Trapper image and metadata.",
  },
]

interface Props {
  onBack: () => void
  /** Tells whether a utility is open: the list of them has nothing to lose, a utility may. */
  onBusyChange?: (busy: boolean) => void
}

/** The utilities besides uploading and retrieving classifications — each
 * shown in place of the list once chosen. */
export default function UtilsPage({ onBack, onBusyChange }: Props) {
  const [util, setUtil] = useState<Util | null>(null)
  useEffect(() => {
    onBusyChange?.(util !== null)
    return () => onBusyChange?.(false)
  }, [util, onBusyChange])
  const chosen = UTILITIES.find((o) => o.value === util)
  usePageTrail({
    title: chosen?.title ?? 'Utilities', parents: chosen ? ['Utilities'] : [], icon: chosen?.icon ?? TRAIL_ICONS.utils,
  })

  if (util === 'download-subject-sets') return <DownloadSubjectSetsPage onBack={() => setUtil(null)} />
  if (util === 'validate') return <ValidationPage onBack={() => setUtil(null)} />
  if (util === 'update-metadata') return <UpdateMetadataPage onBack={() => setUtil(null)} />
  if (util === 'subjects') return <SubjectsPage onBack={() => setUtil(null)} />
  if (util === 'setup') return <SetupWizardPage onDone={() => setUtil(null)} onBack={() => setUtil(null)} />

  return (
    <div>
      <PageTitle title="Utilities" description="Maintenance and checks for images already in Zooniverse." />
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {UTILITIES.map((u) => <UtilityCard key={u.value} icon={u.icon} title={u.title} description={u.description} onClick={() => setUtil(u.value)} />)}
      </div>
      <div className="mt-10">
        <BackButton onClick={onBack} />
      </div>
    </div>
  )
}
