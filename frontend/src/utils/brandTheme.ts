// The site theme's rules (design brief 3.1 to 3.3): which brand colours pass, the
// nearest one that does, the brand colour of dark mode, and the radii and fonts
// an admin may choose. settings-svc checks the same rules on the server
// (models/theme.py); tests/contracts/theme.json holds both to one list.

import { contrastRatio } from '@/utils/wcagContrast'

/** WCAG 2.1 AA for normal text. */
const AA = 4.5
/** The derived dark colour aims a little above AA. */
const DARK_TARGET = 5

/** What the light brand colour must be readable with: the text on it, and the page under it. */
const LIGHT_PAIRS = ['#ffffff', '#f8f9fb']
/** The three dark surfaces, and the dark text that goes on the dark brand colour. */
const DARK_PAIRS = ['#0f1217', '#161a21', '#1b2028', '#0e1116']

export const DEFAULT_BRAND = '#133250'
export const PRESETS = [
  { name: 'Navy', light: '#133250' },
  { name: 'Green', light: '#1b8254' },
  { name: 'Blue', light: '#1469f4' },
  { name: 'Terracotta', light: '#b15a26' },
  { name: 'Purple', light: '#8250f5' },
  { name: 'Near-black', light: '#111111' },
]

export const RADII = [0, 3, 6, 10, 16, 24]
export const DEFAULT_RADIUS = 6

export interface SiteFont {
  name: string
  /** The font-family value stored in the settings. */
  family: string
}
/** Sans-serif fonts that suit the design (DD-3); the app serves them itself. */
export const SITE_FONTS: SiteFont[] = [
  { name: 'Geist', family: 'Geist, system-ui, sans-serif' },
  ...['Inter', 'IBM Plex Sans', 'Source Sans 3', 'Public Sans'].map(name => ({
    name,
    family: `"${name}", system-ui, sans-serif`,
  })),
]
export const DEFAULT_FONT = SITE_FONTS[0]

// ── Contrast ─────────────────────────────────────────────────────────────────

const HEX = /^#[0-9a-f]{6}$/i
export const isHex = (value: unknown): value is string =>
  typeof value === 'string' && HEX.test(value)

const passes = (colour: string, pairs: string[], target: number) =>
  pairs.every(other => (contrastRatio(colour, other) ?? 0) >= target)

/** White text on it, and the colour as text on the page, reach 4.5:1. */
export const passesLight = (hex: string) => passes(hex, LIGHT_PAIRS, AA)
/** Dark text on it, and the colour as text on the dark surfaces, reach 4.5:1. */
export const passesDark = (hex: string) => passes(hex, DARK_PAIRS, AA)

export interface Measured {
  what: string
  ratio: number
  ok: boolean
}
const measure = (hex: string, pairs: Record<string, string[]>): Measured[] =>
  Object.entries(pairs).map(([what, others]) => {
    const ratio = Math.min(...others.map(other => contrastRatio(hex, other) ?? 0))
    return { what, ratio, ok: ratio >= AA }
  })
/** The checks of a light brand colour, for showing. */
export const measureLight = (hex: string) =>
  measure(hex, { 'White text on it': [LIGHT_PAIRS[0]], 'As text on the page': [LIGHT_PAIRS[1]] })
/** The checks of a dark brand colour, for showing. */
export const measureDark = (hex: string) =>
  measure(hex, {
    'Dark text on it': [DARK_PAIRS[3]],
    'As text on dark surfaces': DARK_PAIRS.slice(0, 3),
  })

// ── Shades: the same hue and saturation, another lightness ───────────────────

type Hsl = [number, number, number]

function toHsl(hex: string): Hsl {
  const [r, g, b] = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255)
  const max = Math.max(r, g, b)
  const min = Math.min(r, g, b)
  const l = (max + min) / 2
  const d = max - min
  if (!d) return [0, 0, l]
  const h = max === r ? ((g - b) / d) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4
  return [(h * 60 + 360) % 360, d / (1 - Math.abs(2 * l - 1)), l]
}

function toHex([h, s, l]: Hsl): string {
  const a = s * Math.min(l, 1 - l)
  const channel = (n: number) => {
    const k = (n + h / 30) % 12
    const value = l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1))
    return Math.round(255 * value)
      .toString(16)
      .padStart(2, '0')
  }
  return `#${channel(0)}${channel(8)}${channel(4)}`
}

/** The first shade that passes, going darker (-1) or lighter (1) a tenth of a percent at a time. */
function shade(hex: string, direction: -1 | 1, ok: (hex: string) => boolean): string {
  if (ok(hex)) return hex.toLowerCase()
  const [h, s, l] = toHsl(hex)
  for (let step = 1; step <= 1000; step++) {
    const lightness = Math.min(1, Math.max(0, l + (direction * step) / 1000))
    const candidate = toHex([h, s, lightness])
    if (ok(candidate)) return candidate
  }
  // Black passes every light check and white every dark one, so this isn't reached
  return direction < 0 ? '#000000' : '#ffffff'
}

/** The nearest shade of a light brand colour that passes; itself if it does. */
export const nearestLight = (hex: string) => shade(hex, -1, passesLight)
/** The nearest shade of a dark brand colour that passes; itself if it does. */
export const nearestDark = (hex: string) => shade(hex, 1, passesDark)
/** The brand colour of dark mode for a light one (DD-9): lighter until every pair reaches 5:1. */
export const deriveDark = (hex: string) =>
  shade(hex, 1, candidate => passes(candidate, DARK_PAIRS, DARK_TARGET))

// ── Reading a stored theme ───────────────────────────────────────────────────

/**
 * The allowed radius nearest to a stored one ("8px"), the smaller of two. Until
 * 0.14 any length could be stored, and "8px" was stored for a site whose admin
 * had chosen nothing.
 */
export function siteRadius(stored: unknown): number {
  const px =
    typeof stored === 'string' && /^\d+(\.\d+)?(px)?$/.test(stored) ? parseFloat(stored) : NaN
  if (Number.isNaN(px)) return DEFAULT_RADIUS
  return RADII.reduce((best, r) => (Math.abs(r - px) < Math.abs(best - px) ? r : best))
}

/**
 * The offered font a stored font-family names, else the default: the bare
 * "Inter" stored until 0.14 when nobody had chosen a font, or a font no longer
 * offered for the site.
 */
export function siteFont(stored: unknown): SiteFont {
  return SITE_FONTS.find(f => f.family === stored) ?? DEFAULT_FONT
}

/** The theme as the page uses it, from whatever is stored. */
export function readTheme(stored: {
  brand_primary?: unknown
  brand_primary_dark?: unknown
  border_radius?: unknown
  font_family?: unknown
}) {
  // A colour from before the check is kept, even if it fails it: changing a
  // site's colour is the admin's to do, and the Theme page offers the shade.
  const light = isHex(stored.brand_primary) ? stored.brand_primary : DEFAULT_BRAND
  const own = stored.brand_primary_dark
  return {
    light,
    /** The dark colour an admin chose, or null when it is derived. */
    ownDark: isHex(own) && passesDark(own) ? own : null,
    radius: siteRadius(stored.border_radius),
    font: siteFont(stored.font_family),
  }
}
