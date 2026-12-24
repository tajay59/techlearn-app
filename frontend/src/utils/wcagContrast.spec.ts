import { describe, expect, it } from 'vitest'
import { contrastRatio, parseRgb, relativeLuminance, wcagLevel } from './wcagContrast'

describe('parseRgb', () => {
  it.each([
    ['#fff', [255, 255, 255]],
    ['#1a2b3c', [26, 43, 60]],
    ['#1a2b3c80', [26, 43, 60]],
    ['#f008', [255, 0, 0]],
    ['  RGB(1, 2, 3) ', [1, 2, 3]],
    ['rgba(1, 2, 3, 0.5)', [1, 2, 3]],
    ['rgb(1 2 3 / 50%)', [1, 2, 3]],
    ['hsl(30, 100%, 50%)', [255, 128, 0]],
    ['hsl(90, 100%, 50%)', [128, 255, 0]],
    ['hsl(150, 100%, 50%)', [0, 255, 128]],
    ['hsl(210 100% 50%)', [0, 128, 255]],
    ['hsl(270, 100%, 50%)', [128, 0, 255]],
    ['hsl(210, 50%, 25%)', [32, 64, 96]],
    ['hsla(330, 100%, 50%, 1)', [255, 0, 128]],
    ['white', [255, 255, 255]],
    ['Green', [0, 128, 0]],
  ])('reads %s', (css, rgb) => {
    expect(parseRgb(css)).toEqual(rgb)
  })

  it.each(['', 'rebeccapurple', 'var(--ink)', '#12', 'constructor', '__proto__', 'toString'])(
    'gives null for %j',
    css => {
      expect(parseRgb(css)).toBeNull()
    },
  )
})

describe('contrastRatio', () => {
  it('is 21 for black on white and 1 for a colour on itself, either way round', () => {
    expect(relativeLuminance(255, 255, 255)).toBeCloseTo(1, 10)
    expect(relativeLuminance(0, 0, 0)).toBe(0)
    expect(contrastRatio('#000', '#fff')).toBeCloseTo(21, 10)
    expect(contrastRatio('#fff', '#000')).toBeCloseTo(21, 10)
    expect(contrastRatio('#336699', 'rgb(51, 102, 153)')).toBeCloseTo(1, 10)
  })

  it('puts the known greys either side of AA on white', () => {
    // #767676 is the lightest grey that passes 4.5:1 on white; #777777 fails.
    expect(contrastRatio('#767676', '#ffffff')).toBeCloseTo(4.54, 2)
    expect(contrastRatio('#777777', '#ffffff')).toBeCloseTo(4.48, 2)
  })

  it('is null when a colour cannot be read', () => {
    expect(contrastRatio('nonsense', '#fff')).toBeNull()
    expect(contrastRatio('#fff', 'nonsense')).toBeNull()
  })
})

describe('wcagLevel', () => {
  it.each([
    [7, false, 'AAA'],
    [6.99, false, 'AA'],
    [4.5, false, 'AA'],
    [4.49, false, 'fail'],
    [4.5, true, 'AAA'],
    [4.49, true, 'AA'],
    [3, true, 'AA'],
    [2.99, true, 'fail'],
  ] as const)('%s:1, large text %s, is %s', (ratio, large, level) => {
    expect(wcagLevel(ratio, large)).toBe(level)
  })

  it('takes text as normal size unless told otherwise', () => {
    expect(wcagLevel(3)).toBe('fail')
  })
})
