import { expect, it } from 'vitest'
import { highlightLines } from './highlightLines'

const code = (lines: number) => 'x\n'.repeat(lines - 1) + 'x'

it('reads single lines and ranges, each line once and in order', () => {
  expect(highlightLines('7-9, 3, 8', code(10))).toEqual([3, 7, 8, 9])
  expect(highlightLines([2, 1], code(3))).toEqual([1, 2])
})

it('leaves out what it cannot read', () => {
  expect(highlightLines('', code(3))).toEqual([])
  expect(highlightLines(undefined, code(3))).toEqual([])
  expect(highlightLines('one, 3-2, -1, 0, 2', code(3))).toEqual([2])
})

it('stops at the last line of the code', () => {
  expect(highlightLines('2-999999999', code(3))).toEqual([2, 3])
  expect(highlightLines('5', code(3))).toEqual([])
  expect(highlightLines('1-3', undefined)).toEqual([1])
})
