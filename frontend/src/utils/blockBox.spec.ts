import { expect, it } from 'vitest'
import type { AnyBlock } from '@/types/tutorial'
import { blockBox } from './blockBox'

const box = (type: string, style: object, props = {}) =>
  blockBox({ id: 'b', type, style, props } as unknown as AnyBlock)

it('paints the colour on the card of a quiz, and behind a code block', () => {
  expect(box('quiz', { backgroundColor: '#eef' })).toEqual({
    backgroundColor: '#eef',
    '--b-card': '#eef',
  })
  expect(box('code_block', { backgroundColor: '#eef', padding: '1rem' })).toEqual({
    backgroundColor: '#eef',
    padding: '1rem',
  })
})

it('leaves the colour to a block that paints it itself', () => {
  expect(box('paragraph', { backgroundColor: '#eef', color: '' })).toEqual({})
})

it('shows a picture through the card, with the overlay over the picture', () => {
  const picture = { backgroundImage: "url('/media/a')" }
  const set = { _bgType: 'image', _overlayColor: '#102030', _overlayOpacity: 0.6 }
  const layer = 'color-mix(in srgb, #102030 60%, transparent)'
  expect(box('quiz', picture, set)).toEqual({
    '--b-card': 'transparent',
    backgroundImage: `linear-gradient(${layer}, ${layer}), url('/media/a')`,
  })
  expect(box('paragraph', picture, { _bgType: 'image' })).toEqual(picture)
  // Anything but a colour is left out, and the picture stays
  expect(box('paragraph', picture, { ...set, _overlayColor: 'red), url(x' })).toEqual(picture)
})
