import type { ConfirmQuestion } from '@/composables/useConfirm'
import type { ApiProblem } from '@/utils/apiError'

/** Before a tutorial or a series is archived. */
export function archiveQuestion(
  what: 'tutorial' | 'series',
  title: string,
  status: string,
): ConfirmQuestion {
  const readers = status === 'published' ? 'Readers lose this page at once. ' : ''
  const parts = what === 'series' ? 'Its tutorials stay as they are, but leave the series. ' : ''
  return {
    title: `Archive “${title}”?`,
    message: `${readers}${parts}An admin can bring it back as a draft, and it then needs a new review.`,
    accept: 'Archive',
    danger: true,
  }
}

const SHOWN = 5

/** Before files that something still uses go to the trash (`file-in-use`). */
export function inUseQuestion(problem: ApiProblem, chosen: number): ConfirmQuestion {
  const count = (problem.asset_ids as string[] | undefined)?.length ?? 1
  const tutorials = (problem.tutorials as { title: string }[] | undefined) ?? []
  const uses = [
    ...tutorials.map(t => `“${t.title}”`),
    ...((problem.places as string[] | undefined) ?? []),
  ]
  const more = uses.length > SHOWN ? ` and ${uses.length - SHOWN} more` : ''
  const where = uses.length ? `${uses.slice(0, SHOWN).join(', ')}${more}` : 'a deleted tutorial'
  return {
    title: `${count} of ${chosen} ${chosen === 1 ? 'file' : 'files'} ${count === 1 ? 'is' : 'are'} in use`,
    message: `Used by ${where}. In the trash, a file is missing from every page that shows it. It can be restored for 7 days.`,
    accept: `Move ${chosen === 1 ? 'it' : `all ${chosen}`} to the trash`,
    danger: true,
  }
}
