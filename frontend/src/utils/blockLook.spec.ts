import { expect, it } from 'vitest'
import type { AnyBlock } from '@/types/tutorial'
import { blockDefaults } from './blockDefaults'
import { freshLook, lookOf, sameLook, withLook } from './blockLook'

const block = (type: string, props: object, style?: object) =>
  ({ id: 'b', type, props, style, children: [] }) as unknown as AnyBlock
const styled = { backgroundColor: '#102030', padding: '2rem' }

it('takes a look to a block of the same kind, and leaves what it says', () => {
  const from = block(
    'callout',
    { variant: 'warning', body: 'One', accentSide: 'top', _bgType: 'solid' },
    styled,
  )
  const to = block('callout', { variant: 'tip', body: 'Two', accentWidth: 9 }, { margin: '1rem' })
  expect(withLook(to, lookOf(from))).toEqual({
    style: styled,
    props: { variant: 'tip', body: 'Two', accentSide: 'top', _bgType: 'solid' },
  })
})

it('takes only the box to a block of another kind', () => {
  const from = block('table', { striped: true, _bgFit: 'cover' }, styled)
  const to = block('image', { asset_id: 'a', width: '50%' })
  expect(withLook(to, lookOf(from))).toEqual({
    style: styled,
    props: { asset_id: 'a', width: '50%', _bgFit: 'cover' },
  })
})

it('leaves the words, the hidden sizes and the label of a text', () => {
  const keep = {
    content: { semanticTag: 'h1' },
    responsive: { hideOnMobile: true },
    accessibility: { ariaLabel: 'Ohm' },
  }
  const to = block('heading', { text: 'B', textConfig: { ...keep, layout: { width: '9rem' } } })
  const from = block('heading', {
    text: 'A',
    textConfig: { content: { semanticTag: 'h4' }, typography: { color: '#123456' } },
  })
  expect(withLook(to, lookOf(from)).props).toEqual({
    text: 'B',
    textConfig: { ...keep, typography: { color: '#123456' } },
  })
  expect(withLook(to, freshLook('heading')).props).toEqual({ text: 'B', textConfig: keep })
})

it('knows a block that looks like a new one', () => {
  const fresh = freshLook('code_block')
  const code = { ...blockDefaults('code_block'), code: 'x = 1', language: 'cpp' }
  expect(sameLook(lookOf(block('code_block', code)), fresh)).toBe(true)
  // A colour that was set and emptied again counts as none
  expect(sameLook(lookOf(block('code_block', code, { backgroundColor: undefined })), fresh)).toBe(
    true,
  )
  expect(sameLook(lookOf(block('code_block', { ...code, theme: 'nord' })), fresh)).toBe(false)
  expect(sameLook(lookOf(block('code_block', code, styled)), fresh)).toBe(false)
})

it('gives each block a look of its own', () => {
  const from = block('heading', { textConfig: { typography: { color: '#111111' } } }, { ...styled })
  const look = lookOf(from)
  const next = withLook(block('heading', {}), look)
  ;(next.props.textConfig as any).typography.color = '#222222'
  ;(next.style as any).padding = '0'
  expect(lookOf(from)).toEqual(look)
  expect(look.style).toEqual(styled)
})
