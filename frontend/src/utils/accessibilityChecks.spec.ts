import { afterEach, describe, expect, it } from 'vitest'
import type { AnyBlock } from '@/types/tutorial'
import { resolveTextContrast } from './accessibilityChecks'

const block = (type: string, props: object = {}, style: object = {}) =>
  ({ id: 'b', type, props, style, children: [] }) as unknown as AnyBlock
const check = (colour: string, b?: AnyBlock, ...more: [string?, string?, boolean?]) => {
  const r = resolveTextContrast(colour, b, ...more)
  return [r.ratio && Math.round(r.ratio * 10) / 10, r.level, r.source]
}

afterEach(() => document.documentElement.removeAttribute('style'))

describe('what is behind the text', () => {
  it("is a solid hero's own colour", () => {
    const hero = block('hero', { bgType: 'solid' }, { backgroundColor: '#10243f' })
    expect(check('#ffffff', hero)).toEqual([15.6, 'AAA', 'block'])
    expect(check('#0e1116', hero)[1]).toBe('fail')
  })

  it("is the theme's colour for a hero without one", () => {
    document.documentElement.style.setProperty('--hero-bg', '#000000')
    expect(check('#ffffff', block('hero'))).toEqual([21, 'AAA', 'block'])
  })

  it('is the colour of a heading or a paragraph, else the white page', () => {
    expect(check('#ffffff', block('paragraph', {}, { backgroundColor: '#000' }))[0]).toBe(21)
    expect(check('#ffffff', block('paragraph'))).toEqual([1, 'fail', 'page'])
    expect(check('#ffffff')).toEqual([1, 'fail', 'page'])
  })

  it('is the worst colour of a gradient', () => {
    const own = block('hero', { bgType: 'gradient', bgGradient: 'linear-gradient(#000, #fff)' })
    expect(check('#ffffff', own)).toEqual([1, 'fail', 'block'])
    const boxed = block('heading', {}, { backgroundImage: 'linear-gradient(90deg, #000, #333)' })
    expect(check('#ffffff', boxed)).toEqual([12.6, 'AAA', 'block'])
  })

  it('is a picture: the overlay counts at its strength of 0 to 1', () => {
    const picture = (more: object) => block('hero', { bgType: 'image', bgImage: '/p', ...more })
    expect(check('#ffffff', picture({ overlayColor: '#000000', overlayOpacity: 0.8 }))).toEqual([
      12.6,
      'AAA',
      'picture',
    ])
    expect(check('#ffffff', picture({ overlayOpacity: 0.1 }))[1]).toBe('fail')
    expect(check('#ffffff', picture({}))).toEqual([null, null, 'picture'])
  })

  it("is the text's own box, or what the author says", () => {
    const hero = block('hero', { bgType: 'image', bgImage: '/p' })
    expect(check('#ffffff', hero, '#000000')).toEqual([21, 'AAA', 'text'])
    expect(check('#ffffff', hero, '#000000', '#ffffff')).toEqual([1, 'fail', 'manual'])
  })
})

it('counts the opacity of the text', () => {
  expect(check('rgba(0, 0, 0, 0.3)')[1]).toBe('fail')
  expect(check('#0000004d')[1]).toBe('fail')
})

it('asks less of large text', () => {
  expect(check('#888888')[1]).toBe('fail')
  expect(check('#888888', undefined, undefined, undefined, true)[1]).toBe('AA')
})

it("says that it can't tell for a colour it can't read", () => {
  expect(check('var(--ink)')).toEqual([null, null, 'page'])
})
