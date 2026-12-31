// The site theme's colour maths and rules. What passes is written in
// tests/contracts/theme.json, which settings-svc is tested against too, so the
// Theme page and the server can't come to disagree.
/// <reference types="node" />
import fs from 'node:fs'
import { describe, expect, it } from 'vitest'
import {
  DEFAULT_BRAND,
  DEFAULT_FONT,
  DEFAULT_RADIUS,
  PRESETS,
  RADII,
  SITE_FONTS,
  deriveDark,
  isHex,
  measureDark,
  measureLight,
  nearestDark,
  nearestLight,
  passesDark,
  passesLight,
  readTheme,
  siteFont,
  siteRadius,
} from './brandTheme'
import { contrastRatio } from './wcagContrast'
import rules from '../../../tests/contracts/theme.json'

const css = fs
  .readFileSync('src/assets/main.css', 'utf8') // from frontend/, where Vitest runs
  .replace(/\/\*[^]*?\*\/|@import[^;]*;/g, '')

/** The declarations of main.css's rules for `selector`, first one wins. */
function tokens(selector: string): Record<string, string> {
  const found: Record<string, string> = {}
  for (const [, name, body] of css.matchAll(/([^{}]+)\{([^{}]*)\}/g))
    if (name.trim() === selector)
      for (const [, token, value] of body.matchAll(/(--[\w-]+):\s*([^;]+);/g))
        found[token] ??= value.trim()
  return found
}
const light = tokens(':root')
const dark = tokens("[data-theme='dark']")

const hue = (hex: string) => {
  const [r, g, b] = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16))
  const max = Math.max(r, g, b)
  const d = max - Math.min(r, g, b)
  const h = max === r ? (g - b) / d : max === g ? (b - r) / d + 2 : (r - g) / d + 4
  return (h * 60 + 360) % 360
}

describe('the rules shared with settings-svc', () => {
  it('offers the same presets, radii and fonts', () => {
    expect(PRESETS).toEqual(rules.presets.map(({ name, light }) => ({ name, light })))
    expect(RADII.map(r => `${r}px`)).toEqual(rules.radii)
    expect(Object.fromEntries(SITE_FONTS.map(f => [f.name, f.family]))).toEqual(rules.fonts)
  })

  it('accepts every preset, and refuses the colours the server refuses', () => {
    for (const p of rules.presets) {
      expect(passesLight(p.light), p.name).toBe(true)
      expect(passesDark(p.dark), p.name).toBe(true)
    }
    for (const hex of rules.light_refused) expect(passesLight(hex), hex).toBe(false)
    for (const hex of rules.dark_refused) expect(passesDark(hex), hex).toBe(false)
  })

  it('measures against the surfaces and text colours the stylesheet has', () => {
    expect(light['--b-surface']).toBe(rules.surface_light)
    expect(light['--brand-on']).toBe(rules.text_on_light)
    expect([dark['--b-surface'], dark['--b-card'], dark['--b-surface-2']]).toEqual(
      rules.surfaces_dark,
    )
    expect(dark['--brand-on']).toBe(rules.text_on_dark)
  })

  it('starts from the same defaults as the stylesheet', () => {
    expect(light['--brand-light']).toBe(DEFAULT_BRAND)
    expect(light['--brand-dark']).toBe(deriveDark(DEFAULT_BRAND))
    expect(light['--brand-radius']).toBe(`${DEFAULT_RADIUS}px`)
    expect(light['--brand-font']).toContain(DEFAULT_FONT.name)
  })
})

describe('the nearest shade that passes', () => {
  it.each(Object.entries(rules.nearest_light))('of %s is %s', (hex, nearest) => {
    expect(nearestLight(hex)).toBe(nearest)
  })

  it('keeps the hue, passes, and is no darker than it has to be', () => {
    for (const hex of ['#1f8a5b', '#3b82f6', '#c2622a', '#8b5cf6', '#80b5d7']) {
      const near = nearestLight(hex)
      expect(passesLight(near), hex).toBe(true)
      expect(Math.abs(hue(near) - hue(hex)), hex).toBeLessThan(2)
      expect(contrastRatio(near, rules.surface_light), hex).toBeLessThan(4.6)
    }
  })

  it('is the colour itself when it passes', () => {
    expect(nearestLight('#133250')).toBe('#133250')
    expect(nearestLight('#B15A26')).toBe('#b15a26')
    expect(nearestDark('#4e93d5')).toBe('#4e93d5')
  })

  it('goes lighter for dark mode', () => {
    const near = nearestDark('#133250')
    expect(passesDark(near)).toBe(true)
    expect(Math.abs(hue(near) - hue('#133250'))).toBeLessThan(2)
  })

  it('exists for colours without a hue', () => {
    expect(passesLight(nearestLight('#ffffff'))).toBe(true)
    expect(passesDark(nearestDark('#000000'))).toBe(true)
  })
})

describe('the dark brand colour', () => {
  it.each(rules.presets)('made from $name ($light) is $dark', preset => {
    expect(deriveDark(preset.light)).toBe(preset.dark)
  })

  it('reaches 5:1 as text on every dark surface and under the dark text', () => {
    for (const { light } of rules.presets)
      for (const other of [...rules.surfaces_dark, rules.text_on_dark])
        expect(contrastRatio(deriveDark(light), other)).toBeGreaterThanOrEqual(5)
  })
})

describe('what the Theme page shows', () => {
  it('gives the measured figures, the lowest where there are several', () => {
    const [onIt, asText] = measureLight('#3b82f6')
    expect(onIt).toMatchObject({ ok: false })
    expect(onIt.ratio).toBeCloseTo(3.68, 2)
    expect(asText.ratio).toBeLessThan(onIt.ratio)

    const [, dark] = measureDark('#4e93d5')
    expect(dark).toMatchObject({ ok: true })
    expect(dark.ratio).toBeCloseTo(contrastRatio('#4e93d5', '#1b2028') as number, 5)
  })
})

describe('reading a stored theme', () => {
  it('takes what the Theme page saves', () => {
    expect(
      readTheme({
        brand_primary: '#b15a26',
        brand_primary_dark: '#e08a52',
        border_radius: '16px',
        font_family: '"Public Sans", system-ui, sans-serif',
      }),
    ).toEqual({ light: '#b15a26', ownDark: '#e08a52', radius: 16, font: SITE_FONTS[4] })
  })

  it('reads the values older releases stored without anyone choosing them as the defaults', () => {
    expect(readTheme({ border_radius: '8px', font_family: 'Inter' })).toEqual({
      light: DEFAULT_BRAND,
      ownDark: null,
      radius: 6,
      font: DEFAULT_FONT,
    })
  })

  it('keeps a brand colour that was stored before the check', () => {
    expect(readTheme({ brand_primary: '#3b82f6' }).light).toBe('#3b82f6')
  })

  it('ignores what is not a colour, and a dark colour that cannot be read', () => {
    expect(readTheme({ brand_primary: 'navy' }).light).toBe(DEFAULT_BRAND)
    expect(readTheme({ brand_primary: 7 }).light).toBe(DEFAULT_BRAND)
    expect(readTheme({ brand_primary_dark: '#133250' }).ownDark).toBeNull()
    expect(isHex('#fff')).toBe(false)
  })

  it.each([
    ['0px', 0],
    ['0', 0],
    ['4px', 3],
    ['12px', 10],
    ['20px', 16],
    ['999px', 24],
    ['1rem', 6],
    ['', 6],
    [undefined, 6],
  ])('reads the radius %s as %i', (stored, px) => {
    expect(siteRadius(stored)).toBe(px)
  })

  it('falls back to the default font for one no longer offered', () => {
    expect(siteFont('Poppins, sans-serif')).toBe(DEFAULT_FONT)
  })
})
