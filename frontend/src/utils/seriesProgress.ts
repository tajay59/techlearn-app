// Which tutorials a reader has finished, for the parts of a series (PRD SER-3).
// Without an account it is what this device remembers (LRN-1): the reading
// progress the tutorial page keeps in localStorage. Signed in, the account's
// progress is added.
import { allPages } from '@/utils/paging'

const STORAGE_KEY = 'techlearn_progress'

function finishedOnThisDevice(): Set<string> {
  const done = new Set<string>()
  try {
    const stored = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '{}') as Record<
      string,
      { read_percentage?: number }
    >
    for (const [id, p] of Object.entries(stored)) {
      if ((p?.read_percentage ?? 0) >= 100) done.add(id)
    }
  } catch {
    /* unreadable storage: nothing remembered */
  }
  return done
}

export async function finishedTutorials(signedIn: boolean): Promise<Set<string>> {
  const done = finishedOnThisDevice()
  if (!signedIn) return done
  try {
    const records = await allPages<{ tutorial_id: string; completed?: boolean }>('/progress')
    for (const p of records) if (p.completed) done.add(p.tutorial_id)
  } catch {
    /* the device's record is enough */
  }
  return done
}
