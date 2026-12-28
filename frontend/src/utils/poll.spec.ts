import { describe, expect, it } from 'vitest'
import contract from '../../../tests/contracts/poll-options.json'
import type { PollProps } from '@/types/blocks'
import {
  MAX_POLL_OPTIONS,
  newOptionId,
  pollOptions,
  resultsVisibility,
  storedOptions,
} from './poll'

describe('a stored poll means the same as in tutorial-svc', () => {
  it.each(contract.cases)('$name', ({ props, ids, visibility }) => {
    const stored = props as unknown as PollProps
    expect(pollOptions(stored).map(o => o.id)).toEqual(ids)
    expect(resultsVisibility(stored)).toBe(visibility)
  })
})

it('takes the first options of a poll that has too many', () => {
  expect(MAX_POLL_OPTIONS).toBe(contract.max_options)
  const many = Array.from({ length: 5000 }, (_, i) => `Option ${i}`)
  const ids = pollOptions({ options: many } as PollProps).map(o => o.id)
  expect(ids).toEqual(Array.from({ length: MAX_POLL_OPTIONS }, (_, i) => `o${i + 1}`))
})

describe('what the builder stores', () => {
  it('keeps the texts, for the previous release, and the IDs', () => {
    const options = [
      { id: 'o2', text: 'No' },
      { id: newOptionId(), text: 'Maybe' },
    ]
    const stored = storedOptions(options)
    expect(stored.options).toEqual(['No', 'Maybe'])
    expect(pollOptions(stored)).toEqual(options)
  })

  it('gives a new option an ID that the API takes', () => {
    expect(newOptionId()).toMatch(/^[A-Za-z0-9_-]{1,64}$/)
    expect(newOptionId()).not.toBe(newOptionId())
  })
})
