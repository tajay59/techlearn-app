import { expect, it } from 'vitest'
import type { AnyBlock } from '@/types/tutorial'
import { copyBlock } from './blockCopy'

const block = (id: string, type: string, props: object, children: AnyBlock[] = []) =>
  ({ id, type, props, children }) as unknown as AnyBlock

it('gives a block and the blocks inside it IDs of their own', () => {
  const tabs = block('t', 'tabs', { tabs: [{ id: 'one', blockIds: ['in', 'out', 'text'] }] }, [
    block('in', 'button', { url: 'text' }),
    block('out', 'button', { url: 'elsewhere' }),
    block('text', 'paragraph', { text: 'in' }),
  ])
  const before = JSON.stringify(tabs)
  const copy = copyBlock(tabs)
  expect(JSON.stringify(tabs)).toBe(before)

  const ids = copy.children!.map(c => c.id)
  expect(new Set([copy.id, ...ids, 't', 'in', 'out', 'text']).size).toBe(8)
  expect(copy.props).toEqual({ tabs: [{ id: 'one', blockIds: ids }] })
  // To a block that was copied too, to one that wasn't, and words are words
  expect(copy.children!.map(c => c.props)).toEqual([
    { url: ids[2] },
    { url: 'elsewhere' },
    { text: 'in' },
  ])
})
