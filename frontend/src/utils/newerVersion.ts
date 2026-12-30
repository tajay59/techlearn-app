import type { NewerVersion } from '@/stores/builder'

/** "someone else saved version 12 on 27 Dec, 14:02", for a sentence. */
export function whoSaved(newer: NewerVersion, me: string | undefined): string {
  const when = new Date(newer.savedAt).toLocaleString('en-GB', {
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  })
  const who = newer.savedBy === me ? 'you saved' : 'someone else saved'
  const where = newer.savedBy === me ? ', in another window or on another device' : ''
  return `${who} version ${newer.number} on ${when}${where}`
}
