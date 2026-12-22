// Series (PRD section 6.5): one project in several tutorials, with its own page.
// Shapes of tutorial-svc's /api/v1/series routes (models/series.py).
import type { TutorialDifficulty, TutorialStatus } from '@/types/tutorial'

export type SeriesStatus = TutorialStatus

export interface SeriesPart {
  number: number
  tutorial_id: string
  title: string
  /** Set only for a published tutorial; without it the part is "coming soon". */
  slug: string | null
  available: boolean
  read_time_minutes: number | null
  difficulty: string | null
}

/** The series page as readers see it: the published version, or a preview. */
export interface PublicSeries {
  id: string
  slug: string
  title: string
  summary: string
  what_you_build: string
  cover_asset_id: string | null
  difficulty: string | null
  track: { id: string; name: string; slug: string } | null
  total_minutes: number | null
  parts: SeriesPart[]
  published_at: string | null
  preview_version_number: number | null
}

/** A published series in a list (home page, search). */
export interface SeriesCardData {
  id: string
  slug: string
  title: string
  summary: string
  cover_asset_id: string | null
  difficulty: string | null
  category: string | null
  tutorial_count: number
  published_at: string | null
}

export interface SeriesContent {
  title: string
  summary: string
  what_you_build: string
  cover_asset_id: string | null
  difficulty: TutorialDifficulty | null
  track_id: string | null
  items: { tutorial_id: string; title: string }[]
}

export interface SeriesItemState {
  tutorial_id: string
  title: string
  current_title: string | null
  slug: string | null
  /** null: the tutorial was deleted. */
  status: TutorialStatus | null
  author_id: string | null
  author_name: string | null
  read_time_minutes: number | null
}

export interface SeriesWorkflow {
  status: SeriesStatus
  review_version_id: string | null
  approved_version_id: string | null
  published_version_id: string | null
}

/** The latest version of a series, for its editor. */
export interface SeriesEditorData {
  id: string
  slug: string
  author_id: string
  /** The author's account was deleted: an admin submits the series. */
  author_gone: boolean
  status: SeriesStatus
  workflow: SeriesWorkflow
  version_number: number
  version_id: string | null
  content: SeriesContent
  items: SeriesItemState[]
  published_at: string | null
  created_at: string
  updated_at: string
}

export interface SeriesSummary {
  id: string
  slug: string
  author_id: string
  status: SeriesStatus
  title: string
  tutorial_count: number
  latest_version_number: number
  published_at: string | null
  updated_at: string
}

export interface AddableTutorial {
  id: string
  title: string
  slug: string
  status: TutorialStatus
  author_id: string
  author_name: string | null
  series_id: string | null
}
