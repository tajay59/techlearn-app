import { afterEach, describe, expect, it, vi } from 'vitest'
import {
  BLACK_TEXT,
  INK_TEXT,
  LIGHT_TEXT,
  contrast,
  isCssColour,
  over,
  parseRgba,
  readableOn,
  resolveRgba,
  textOn,
  vuetifyColour,
  type Rgba,
} from './cssColour'

// What the browser computes for the tokens these tests use (assets/main.css).
const TOKENS: Record<string, Rgba> = {
  'var(--b-ink)': [14, 17, 22, 1],
  'var(--b-sky)': [128, 181, 215, 1],
  'var(--b-surface)': [248, 249, 251, 1],
  'oklch(0.85 0.1 200)': [124, 217, 235, 1],
}
const resolve = (v: string) => TOKENS[v] ?? parseRgba(v)

afterEach(() => vi.unstubAllGlobals())

describe('isCssColour', () => {
  it('accepts names, transparent and colour values', () => {
    for (const v of [
      'red',
      'Grey',
      'transparent',
      '#abc',
      '#b15a26',
      'rgba(0,0,0,0.1)',
      'var(--b-sky)',
      'oklch(0.8 0.1 200)',
    ])
      expect(isCssColour(v), v).toBe(true)
  })

  it('refuses empty values, CSS-wide keywords, currentcolor and words that are no colour', () => {
    for (const v of [
      '',
      '  ',
      null,
      undefined,
      'inherit',
      'initial',
      'unset',
      'currentColor',
      'nonsense',
      'grey-lighten-2',
      '#ab',
    ])
      expect(isCssColour(v), String(v)).toBe(false)
  })

  it('asks the browser when it can', () => {
    const supports = vi.fn(() => false)
    vi.stubGlobal('CSS', { supports })
    expect(isCssColour('oklch(nope)')).toBe(false)
    expect(supports).toHaveBeenCalledWith('color', 'oklch(nope)')
    expect(isCssColour('red')).toBe(true) // names are known without asking
  })
})

describe('vuetifyColour', () => {
  it('turns names into hex, which Vuetify applies as a style', () => {
    expect(vuetifyColour('red')).toBe('#ff0000')
    expect(vuetifyColour(' Transparent ')).toBe('#00000000')
    expect(vuetifyColour('var(--b-sky)')).toBe('var(--b-sky)')
  })
})

describe('parseRgba', () => {
  it('reads hex with and without alpha, rgb() in both syntaxes, and names', () => {
    expect(parseRgba('#fff')).toEqual([255, 255, 255, 1])
    expect(parseRgba('#0008')).toEqual([0, 0, 0, 0x88 / 255])
    expect(parseRgba('#b15a26')).toEqual([177, 90, 38, 1])
    expect(parseRgba('#00000000')).toEqual([0, 0, 0, 0])
    expect(parseRgba('rgba(0, 0, 0, 0.1)')).toEqual([0, 0, 0, 0.1])
    expect(parseRgba('rgb(10 20 30 / 50%)')).toEqual([10, 20, 30, 0.5])
    expect(parseRgba('rgb(100%, 0%, 0%)')).toEqual([255, 0, 0, 1])
    expect(parseRgba('transparent')).toEqual([0, 0, 0, 0])
  })

  it('gives null for what only the browser can read', () => {
    for (const v of ['var(--b-sky)', 'oklch(0.8 0.1 200)', 'rgb(1, 2)', 'rgb(a, b, c)', 'nonsense'])
      expect(parseRgba(v), v).toBeNull()
  })
})

describe('resolveRgba', () => {
  it('reads plain values without the page, and refuses empty values and non-colours', () => {
    expect(resolveRgba('red', null)).toEqual([255, 0, 0, 1])
    expect(resolveRgba('', null)).toBeNull()
    expect(resolveRgba('var(--b-sky)', null)).toBeNull()
    expect(resolveRgba('nonsense')).toBeNull()
  })
})

describe('over and contrast', () => {
  it('composites alpha and measures WCAG contrast', () => {
    expect(over([0, 0, 0, 0.5], [255, 255, 255, 1])).toEqual([127.5, 127.5, 127.5, 1])
    expect(contrast([0, 0, 0, 1], [255, 255, 255, 1])).toBeCloseTo(21)
  })
})

describe('textOn: the text on a filled colour', () => {
  const card = '#ffffff'
  it('is light on dark fills', () => {
    expect(textOn('#133250', card, resolve)).toBe(LIGHT_TEXT)
    expect(textOn('#9a5700', card, resolve)).toBe(LIGHT_TEXT)
  })

  it('is ink on a light var() token, not white (2.2:1)', () => {
    expect(textOn('var(--b-sky)', card, resolve)).toBe(INK_TEXT)
  })

  it('is ink on a light oklch() colour', () => {
    expect(textOn('oklch(0.85 0.1 200)', card, resolve)).toBe(INK_TEXT)
  })

  it('composites alpha over the card: a 10% black fill is light grey, so ink', () => {
    expect(textOn('rgba(0,0,0,0.1)', card, resolve)).toBe(INK_TEXT)
    expect(textOn('#00000000', card, resolve)).toBe(INK_TEXT)
  })

  it('is ink on mid colours where ink reads better than white', () => {
    expect(textOn('#ff0000', card, resolve)).toBe(INK_TEXT)
  })

  it('is black on the mid fills where neither white nor ink reaches 4.5:1', () => {
    // #787878: white 4.42:1, ink 4.27:1, black 4.76:1
    expect(textOn('#787878', card, resolve)).toBe(BLACK_TEXT)
  })

  it('is ink when the fill cannot be measured or is missing', () => {
    expect(textOn('var(--unknown)', card, resolve)).toBe(INK_TEXT)
    expect(textOn('', card, resolve)).toBe(INK_TEXT)
    expect(textOn(undefined, card, resolve)).toBe(INK_TEXT)
    expect(textOn('#133250', card, () => null)).toBe(INK_TEXT)
  })
})

describe('readableOn: text in an author colour on the page', () => {
  const page = 'var(--b-surface)'
  it('keeps colours that read', () => {
    expect(readableOn('#9a5700', page, 0, resolve)).toBe('#9a5700')
    expect(readableOn('#133250', page, 0, resolve)).toBe('#133250')
  })

  it('gives ink for pale, transparent, unknown or missing colours', () => {
    expect(readableOn('var(--b-sky)', page, 0, resolve)).toBe(INK_TEXT)
    expect(readableOn('#ffff00', page, 0, resolve)).toBe(INK_TEXT)
    expect(readableOn('#00000000', page, 0, resolve)).toBe(INK_TEXT)
    expect(readableOn('rgba(0,0,0,0.1)', page, 0, resolve)).toBe(INK_TEXT)
    expect(readableOn('var(--unknown)', page, 0, resolve)).toBe(INK_TEXT)
    expect(readableOn(undefined, page, 0, resolve)).toBe(INK_TEXT)
  })
})

describe('names found on Object.prototype', () => {
  const KEYS = ['constructor', '__proto__', 'toString', 'hasOwnProperty', 'valueOf']
  it('are no colour, and measuring them does not throw', () => {
    for (const key of KEYS) {
      expect(isCssColour(key), key).toBe(false)
      expect(vuetifyColour(key), key).toBe(key)
      expect(parseRgba(key), key).toBeNull()
      expect(resolveRgba(key), key).toBeNull()
      expect(textOn(key, '#ffffff'), key).toBe(INK_TEXT)
      expect(readableOn(key, '#ffffff'), key).toBe(INK_TEXT)
    }
  })
})

describe('readableOn on a tonal wash of its own colour', () => {
  const card = '#ffffff'
  it('measures the text on the tint, not on the bare card', () => {
    // #2e7d5b: 5.0:1 on white, under 4.5:1 on a 12% wash of itself
    expect(readableOn('#2e7d5b', card, 0, resolve)).toBe('#2e7d5b')
    expect(readableOn('#2e7d5b', card, 0.12, resolve)).toBe(INK_TEXT)
    // the danger and info status colours pass on their 8% wash (design brief 3.2)
    expect(readableOn('#c0262d', card, 0.08, resolve)).toBe('#c0262d')
    expect(readableOn('#1f5fcc', card, 0.08, resolve)).toBe('#1f5fcc')
    expect(readableOn('#133250', card, 0.12, resolve)).toBe('#133250')
  })
})
