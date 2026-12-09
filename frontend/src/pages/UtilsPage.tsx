// SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
// SPDX-License-Identifier: GPL-3.0-or-later
// Project: https://github.com/wildintelproject/wildintel-zooniverse
import { useState } from 'react'
import { PageTitle } from '../components/PageBar'
import OptionCards from '../components/OptionCards'
import { TRAIL_ICONS, usePageTrail } from '../components/Trail'
import type { Option } from '../components/OptionCards'
import DownloadSubjectSetsPage from './DownloadSubjectSetsPage'
import UpdateMetadataPage from './UpdateMetadataPage'
import SubjectsPage from './SubjectsPage'
import ValidationPage from './ValidationPage'
import SetupWizardPage from './SetupWizardPage'
import ReportsDashboardPage from './ReportsDashboardPage'

export type Util = 'update-metadata' | 'download-subject-sets' | 'validate' | 'subjects' | 'reports' | 'setup'

/** wildintel-tools' own zooniverse utilities (update-metadata, download_ss,
 * and the check-* commands). */
const UTIL_OPTIONS: (Option<Util> & { /** Said beside the path in the header. */ summary: string })[] = [
  {
    value: 'update-metadata', summary: 'Rewrite subjects’ metadata from Trapper', emoji: '🏷️', title: 'Update metadata',
    description: "Rewrite the metadata of a subject set's subjects from Trapper — e.g. for subjects uploaded by older tools.",
    available: true,
  },
  {
    value: 'download-subject-sets', summary: 'Subject sets’ images, to this computer', emoji: '🖼️', title: 'Download subject sets',
    description: 'Download the images of one or more Zooniverse subject sets to this computer.',
    available: true,
  },
  {
    value: 'validate', summary: 'Check a subject set against Trapper', emoji: '🔍', title: 'Validation & audit',
    description: 'Check a subject set against its Trapper collection: missing, extra, duplicated or untraceable images, and their metadata.',
    available: true,
  },
  {
    value: 'subjects', summary: 'Look subjects up in Zooniverse', emoji: '🔎', title: 'Subjects',
    description: "Look Zooniverse subjects up by id, or browse a subject set's: their image, Trapper image and metadata.",
    available: true,
  },
  {
    value: 'reports', summary: 'What was uploaded and imported, and its reports', emoji: '📋', title: 'Reports',
    description: 'Everything the app has done — image uploads, imports of classifications, validations — and the report of each one.',
    available: true,
  },
  {
    value: 'setup', summary: 'Accounts and the way of working', emoji: '🧭', title: 'Initial setup',
    description: 'A guide to set the application up: the Trapper and Zooniverse accounts, the way of working and the default projects.',
    available: true,
  },
]

const btnOutline = 'px-4 py-2 text-sm border border-zinc-300 dark:border-zinc-600 text-zinc-700 dark:text-zinc-300 rounded hover:bg-zinc-100 dark:hover:bg-zinc-700 transition-colors'

interface Props {
  onBack: () => void
}

/** The utilities besides uploading and retrieving classifications — each
 * shown in place of the list once chosen. */
export default function UtilsPage({ onBack }: Props) {
  const [util, setUtil] = useState<Util | null>(null)
  const chosen = UTIL_OPTIONS.find((o) => o.value === util)
  usePageTrail({
    title: chosen?.title ?? 'Utilities', parents: chosen ? ['Utilities'] : [], icon: TRAIL_ICONS.utils,
    description: chosen?.summary ?? 'Maintenance and checks in Zooniverse',
  })

  if (util === 'download-subject-sets') return <DownloadSubjectSetsPage onBack={() => setUtil(null)} />
  if (util === 'validate') return <ValidationPage onBack={() => setUtil(null)} />
  if (util === 'update-metadata') return <UpdateMetadataPage onBack={() => setUtil(null)} />
  if (util === 'subjects') return <SubjectsPage onBack={() => setUtil(null)} />
  if (util === 'reports') return <ReportsDashboardPage onBack={() => setUtil(null)} />
  if (util === 'setup') return <SetupWizardPage onDone={() => setUtil(null)} onBack={() => setUtil(null)} />

  return (
    <div>
      <PageTitle title="Utilities" description="Maintenance and checks for images already in Zooniverse." />
      <OptionCards options={UTIL_OPTIONS} selected={null} onChoose={setUtil} columns={3} />
      <div className="mt-10">
        <button type="button" className={btnOutline} onClick={onBack}>Back</button>
      </div>
    </div>
  )
}
