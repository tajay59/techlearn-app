import { expect, it } from 'vitest'
import type { ApiProblem } from './apiError'
import { archiveQuestion, inUseQuestion } from './questions'

const inUse = (more: object) =>
  ({ type: 'x/file-in-use', title: '', status: 409, detail: '', ...more }) as ApiProblem

it('says what archiving does to readers and to the tutorials of a series', () => {
  expect(archiveQuestion('tutorial', 'Ohm', 'published').message).toMatch(/^Readers lose/)
  expect(archiveQuestion('tutorial', 'Ohm', 'draft').message).toMatch(/^An admin can/)
  expect(archiveQuestion('series', 'Basics', 'draft').message).toMatch(/leave the series/)
})

it('names where the files are used, the first five of many', () => {
  const tutorials = [1, 2, 3, 4, 5, 6].map(n => ({ title: `T${n}` }))
  const many = inUseQuestion(inUse({ asset_ids: ['a', 'b'], tutorials, places: ['a track'] }), 9)
  expect(many.title).toBe('2 of 9 files are in use')
  expect(many.message).toContain('“T5” and 2 more.')
  expect(many.accept).toBe('Move all 9 to the trash')
  const one = inUseQuestion(inUse({ asset_ids: ['a'], tutorials: [], places: [] }), 1)
  expect([one.title, one.accept]).toEqual(['1 of 1 file is in use', 'Move it to the trash'])
  expect(one.message).toContain('a deleted tutorial')
})
