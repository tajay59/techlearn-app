import { describe, expect, it } from 'vitest'
import {
  apiErrorMessage,
  apiProblem,
  isRateLimit,
  problemKind,
  uploadErrorMessage,
} from './apiError'

const problem = (kind: string, more = {}) => ({
  type: `https://tutorials.yanacreations.com/problems/${kind}`,
  title: 'A title',
  status: 409,
  detail: 'A sentence for the reader.',
  ...more,
})
const refused = (data: unknown) => ({ response: { data } })

describe('an error answer', () => {
  it('says what kind it is, and why, in a sentence', () => {
    const err = refused(problem('already-exists', { field: 'slug' }))
    expect(problemKind(err)).toBe('already-exists')
    expect(apiErrorMessage(err)).toBe('A sentence for the reader.')
    expect(apiProblem(err)?.field).toBe('slug')
  })

  it.each([
    ['no answer', new Error('offline')],
    ["a proxy's page", refused('<html>502 Bad Gateway</html>')],
    ['an empty answer', refused(null)],
    ['another JSON answer', refused({ detail: 'Not a problem' })],
    ['nothing', undefined],
  ])('has no words of the server for %s', (_, err) => {
    expect(apiProblem(err)).toBeUndefined()
    expect(problemKind(err)).toBeUndefined()
    expect(apiErrorMessage(err)).toBeUndefined()
  })

  it('tells too many requests from a locked account', () => {
    expect(isRateLimit(refused(problem('rate-limited')))).toBe(true)
    expect(isRateLimit(refused(problem('account-locked')))).toBe(false)
  })

  it('is read from an upload too', () => {
    expect(uploadErrorMessage(JSON.stringify(problem('payload-too-large')))).toBe(
      'A sentence for the reader.',
    )
    expect(uploadErrorMessage('<html>')).toBeUndefined()
  })
})
