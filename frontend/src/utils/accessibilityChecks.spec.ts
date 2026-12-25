import { describe, expect, it } from 'vitest'
import type { HeroProps } from '@/types/blocks/hero'
import { resolveTextContrast } from './accessibilityChecks'
import { contrastRatio } from './wcagContrast'

const hero = (props: Partial<HeroProps>) => props as HeroProps
const WHITE = '#ffffff'

describe('the background that text in a hero is measured against', () => {
  it('is white when nothing says otherwise', () => {
    for (const props of [
      undefined,
      hero({}),
      hero({ bgType: 'solid' }),
      hero({ bgType: 'gradient' }),
    ])
      expect(resolveTextContrast('#767676', props)).toEqual({
        ratio: contrastRatio('#767676', WHITE),
        level: 'AA',
        background: WHITE,
        approximate: false,
        source: 'fallback',
      })
  })

  it('is the colour typed by hand first, then the text’s own, then the hero’s', () => {
    const navy = hero({ bgType: 'solid', bgGradientStops: [{ color: '#000080', position: 0 }] })
    const seen = (own?: string, typed?: string) => {
      const { background, source } = resolveTextContrast(WHITE, navy, own, typed)
      return [background, source]
    }
    expect(seen('#111111', '#222222')).toEqual(['#222222', 'element'])
    expect(seen('#111111')).toEqual(['#111111', 'element'])
    expect(seen()).toEqual(['#000080', 'hero'])
    // A colour half typed, or one that can't be read, is passed over.
    expect(seen('var(--ink)', '#2')).toEqual(['#000080', 'hero'])
  })

  it.each<[string, Partial<HeroProps>, string, boolean]>([
    ['a solid colour', { bgType: 'solid', bgGradient: '#123456' }, '#123456', false],
    [
      'a gradient’s first stop',
      {
        bgType: 'gradient',
        bgGradient: 'linear-gradient(90deg, #aaaaaa, #bbbbbb)',
        bgGradientStops: [
          { color: '#112233', position: 0 },
          { color: '#ffffff', position: 100 },
        ],
      },
      '#112233',
      true,
    ],
    [
      'the first colour in a gradient’s CSS',
      { bgType: 'gradient', bgGradient: 'linear-gradient(135deg, rgb(10, 20, 30) 0%, #fff 100%)' },
      'rgb(10, 20, 30)',
      true,
    ],
    [
      'an image under its overlay',
      { bgType: 'image', overlayColor: '#000000', overlayOpacity: 50 },
      'rgb(64,64,64)',
      true,
    ],
    [
      'a video hidden by its overlay',
      { bgType: 'video', overlayColor: '#0a141e', overlayOpacity: 100 },
      'rgb(10,20,30)',
      true,
    ],
    [
      'an image under an overlay that lets everything through',
      { bgType: 'image', overlayColor: '#000000', overlayOpacity: 0 },
      'rgb(128,128,128)',
      true,
    ],
    ['an image alone, taken as dark', { bgType: 'image' }, '#1a1a1a', true],
    [
      'an image whose overlay can’t be read',
      { bgType: 'image', overlayColor: 'nonsense', overlayOpacity: 50 },
      '#1a1a1a',
      true,
    ],
  ])('is %s', (_, props, background, approximate) => {
    expect(resolveTextContrast(WHITE, hero(props))).toMatchObject({
      background,
      approximate,
      source: 'hero',
      ratio: contrastRatio(WHITE, background),
    })
  })
})

describe('the level of text in a hero', () => {
  it('fails pale grey on white, and passes a darker one', () => {
    expect(resolveTextContrast('#cccccc', undefined).level).toBe('fail')
    expect(resolveTextContrast('#595959', undefined).level).toBe('AAA')
  })

  it('asks less of large text', () => {
    const level = (large?: boolean) =>
      resolveTextContrast('#949494', undefined, undefined, undefined, large).level
    expect(level()).toBe('fail')
    expect(level(true)).toBe('AA')
  })

  it('is unknown, not a pass, for a colour that can’t be read', () => {
    expect(resolveTextContrast('var(--ink)', undefined)).toMatchObject({ ratio: null, level: null })
  })
})
