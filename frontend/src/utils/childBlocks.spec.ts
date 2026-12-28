import { expect, it } from 'vitest'
import type { AnyBlock } from '@/types/tutorial'
import { childBlocks } from './childBlocks'

const child = (id: string, visible = true) => ({ id, visible }) as AnyBlock
const ids = (slots: AnyBlock[][]) => slots.map(s => s.map(c => c.id))

it('gives each tab its own blocks, in the order of the tab', () => {
  const children = [child('a'), child('b'), child('c')]
  expect(ids(childBlocks(children, [{ blockIds: ['c', 'a'] }, { blockIds: ['b'] }, {}]))).toEqual([
    ['c', 'a'],
    ['b'],
    [],
  ])
})

it('shows a block once, however often it is named', () => {
  const slots = [{ blockIds: ['a', 'a', 'b'] }, { blockIds: ['a', 'gone'] }]
  expect(ids(childBlocks([child('a'), child('b')], slots))).toEqual([['a', 'b'], []])
  expect(childBlocks(undefined, slots)).toEqual([[], []])
})

it('leaves out a block that the author has hidden', () => {
  expect(ids(childBlocks([child('a', false), child('b')], [{ blockIds: ['a', 'b'] }]))).toEqual([
    ['b'],
  ])
})
