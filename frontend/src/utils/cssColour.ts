// Colours authors type into blocks (a timeline's dot colour, a procedure's step
// colour): CSS colour names, hex, rgb(), oklch(), var(--token) and the like.
//
// Two things need more than the string itself:
// - Vuetify styles a colour prop only when it starts with # or a function such
//   as rgb( or var(; anything else becomes a class (bg-red) that this app
//   doesn't build. So a colour name is handed to Vuetify as its hex value.
// - Choosing a text colour for a filled background means measuring it, and
//   var(), oklch() and colours with alpha can only be measured in the browser.

import { ref } from 'vue'
import { relativeLuminance } from '@/utils/wcagContrast'

/** [r, g, b] 0-255 and alpha 0-1. */
export type Rgba = [number, number, number, number]

/** The CSS named colours (CSS Color 4), as hex. */
const NAMES: Record<string, string> = {
  aliceblue: '#f0f8ff',
  antiquewhite: '#faebd7',
  aqua: '#00ffff',
  aquamarine: '#7fffd4',
  azure: '#f0ffff',
  beige: '#f5f5dc',
  bisque: '#ffe4c4',
  black: '#000000',
  blanchedalmond: '#ffebcd',
  blue: '#0000ff',
  blueviolet: '#8a2be2',
  brown: '#a52a2a',
  burlywood: '#deb887',
  cadetblue: '#5f9ea0',
  chartreuse: '#7fff00',
  chocolate: '#d2691e',
  coral: '#ff7f50',
  cornflowerblue: '#6495ed',
  cornsilk: '#fff8dc',
  crimson: '#dc143c',
  cyan: '#00ffff',
  darkblue: '#00008b',
  darkcyan: '#008b8b',
  darkgoldenrod: '#b8860b',
  darkgray: '#a9a9a9',
  darkgreen: '#006400',
  darkgrey: '#a9a9a9',
  darkkhaki: '#bdb76b',
  darkmagenta: '#8b008b',
  darkolivegreen: '#556b2f',
  darkorange: '#ff8c00',
  darkorchid: '#9932cc',
  darkred: '#8b0000',
  darksalmon: '#e9967a',
  darkseagreen: '#8fbc8f',
  darkslateblue: '#483d8b',
  darkslategray: '#2f4f4f',
  darkslategrey: '#2f4f4f',
  darkturquoise: '#00ced1',
  darkviolet: '#9400d3',
  deeppink: '#ff1493',
  deepskyblue: '#00bfff',
  dimgray: '#696969',
  dimgrey: '#696969',
  dodgerblue: '#1e90ff',
  firebrick: '#b22222',
  floralwhite: '#fffaf0',
  forestgreen: '#228b22',
  fuchsia: '#ff00ff',
  gainsboro: '#dcdcdc',
  ghostwhite: '#f8f8ff',
  gold: '#ffd700',
  goldenrod: '#daa520',
  gray: '#808080',
  green: '#008000',
  greenyellow: '#adff2f',
  grey: '#808080',
  honeydew: '#f0fff0',
  hotpink: '#ff69b4',
  indianred: '#cd5c5c',
  indigo: '#4b0082',
  ivory: '#fffff0',
  khaki: '#f0e68c',
  lavender: '#e6e6fa',
  lavenderblush: '#fff0f5',
  lawngreen: '#7cfc00',
  lemonchiffon: '#fffacd',
  lightblue: '#add8e6',
  lightcoral: '#f08080',
  lightcyan: '#e0ffff',
  lightgoldenrodyellow: '#fafad2',
  lightgray: '#d3d3d3',
  lightgreen: '#90ee90',
  lightgrey: '#d3d3d3',
  lightpink: '#ffb6c1',
  lightsalmon: '#ffa07a',
  lightseagreen: '#20b2aa',
  lightskyblue: '#87cefa',
  lightslategray: '#778899',
  lightslategrey: '#778899',
  lightsteelblue: '#b0c4de',
  lightyellow: '#ffffe0',
  lime: '#00ff00',
  limegreen: '#32cd32',
  linen: '#faf0e6',
  magenta: '#ff00ff',
  maroon: '#800000',
  mediumaquamarine: '#66cdaa',
  mediumblue: '#0000cd',
  mediumorchid: '#ba55d3',
  mediumpurple: '#9370db',
  mediumseagreen: '#3cb371',
  mediumslateblue: '#7b68ee',
  mediumspringgreen: '#00fa9a',
  mediumturquoise: '#48d1cc',
  mediumvioletred: '#c71585',
  midnightblue: '#191970',
  mintcream: '#f5fffa',
  mistyrose: '#ffe4e1',
  moccasin: '#ffe4b5',
  navajowhite: '#ffdead',
  navy: '#000080',
  oldlace: '#fdf5e6',
  olive: '#808000',
  olivedrab: '#6b8e23',
  orange: '#ffa500',
  orangered: '#ff4500',
  orchid: '#da70d6',
  palegoldenrod: '#eee8aa',
  palegreen: '#98fb98',
  paleturquoise: '#afeeee',
  palevioletred: '#db7093',
  papayawhip: '#ffefd5',
  peachpuff: '#ffdab9',
  peru: '#cd853f',
  pink: '#ffc0cb',
  plum: '#dda0dd',
  powderblue: '#b0e0e6',
  purple: '#800080',
  rebeccapurple: '#663399',
  red: '#ff0000',
  rosybrown: '#bc8f8f',
  royalblue: '#4169e1',
  saddlebrown: '#8b4513',
  salmon: '#fa8072',
  sandybrown: '#f4a460',
  seagreen: '#2e8b57',
  seashell: '#fff5ee',
  sienna: '#a0522d',
  silver: '#c0c0c0',
  skyblue: '#87ceeb',
  slateblue: '#6a5acd',
  slategray: '#708090',
  slategrey: '#708090',
  snow: '#fffafa',
  springgreen: '#00ff7f',
  steelblue: '#4682b4',
  tan: '#d2b48c',
  teal: '#008080',
  thistle: '#d8bfd8',
  tomato: '#ff6347',
  turquoise: '#40e0d0',
  violet: '#ee82ee',
  wheat: '#f5deb3',
  white: '#ffffff',
  whitesmoke: '#f5f5f5',
  yellow: '#ffff00',
  yellowgreen: '#9acd32',
  transparent: '#00000000',
}
/** A Map, so that keys such as constructor or __proto__ aren't found on Object.prototype. */
const NAMED = new Map(Object.entries(NAMES))

/** Values CSS accepts for color that aren't a colour of their own. */
const NOT_A_COLOUR = new Set([
  'inherit',
  'initial',
  'unset',
  'revert',
  'revert-layer',
  'currentcolor',
])

/** What a colour value looks like: hex, or a function such as rgb(), oklch() or var(). */
const COLOUR_SHAPE = /^(#(?:[0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})|[a-z-]+\(.*\))$/i

/** True if the value is a CSS colour of its own: a name, transparent, hex, rgb(), oklch(), var(--token)... */
export function isCssColour(value: string | null | undefined): boolean {
  const v = value?.trim().toLowerCase()
  if (!v || NOT_A_COLOUR.has(v)) return false
  if (NAMED.has(v)) return true
  // A word is a colour only if it's one of the names; hex and functions
  // (oklch(), var(), color-mix()...) are checked by the browser.
  if (!COLOUR_SHAPE.test(v)) return false
  const css = globalThis.CSS
  return typeof css?.supports === 'function' ? css.supports('color', v) : true
}

/** The colour in a form Vuetify applies as a style: a name becomes its hex value. */
export function vuetifyColour(value: string): string {
  const v = value.trim()
  return NAMED.get(v.toLowerCase()) ?? v
}

// ── Measuring ────────────────────────────────────────────────────────────────

const clamp = (n: number, max: number) => Math.min(max, Math.max(0, n))
/** A channel or alpha written as a number or a percentage. */
const channel = (s: string, max: number) =>
  clamp(s.endsWith('%') ? (parseFloat(s) / 100) * max : parseFloat(s), max)

/** Reads #hex (with alpha), rgb()/rgba() in either syntax, and colour names. Null for anything else. */
export function parseRgba(css: string): Rgba | null {
  const s = css.trim().toLowerCase()
  const hex = (NAMED.get(s) ?? s).match(/^#([0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})$/)
  if (hex) {
    let h = hex[1]
    if (h.length <= 4) h = [...h].map(c => c + c).join('')
    const n = (i: number) => parseInt(h.slice(i, i + 2), 16)
    return [n(0), n(2), n(4), h.length === 8 ? n(6) / 255 : 1]
  }
  const fn = s.match(/^rgba?\(([^)]*)\)$/)
  if (!fn) return null
  const parts = fn[1].split(/[\s,/]+/).filter(Boolean)
  if (parts.length < 3 || parts.length > 4) return null
  if (parts.some(p => !/^-?[\d.]+%?$/.test(p))) return null
  return [
    channel(parts[0], 255),
    channel(parts[1], 255),
    channel(parts[2], 255),
    parts[3] ? channel(parts[3], 1) : 1,
  ]
}

let canvas: CanvasRenderingContext2D | null | undefined

/** Any colour the browser can paint (oklch(), color(), lab()...) as sRGB, from a 1x1 canvas. */
function paint(css: string): Rgba | null {
  if (canvas === undefined) {
    const el = document.createElement('canvas')
    el.width = el.height = 1
    try {
      canvas = el.getContext('2d', { willReadFrequently: true })
    } catch {
      canvas = null
    }
  }
  if (!canvas) return null
  canvas.clearRect(0, 0, 1, 1)
  canvas.fillStyle = css
  canvas.fillRect(0, 0, 1, 1)
  const [r, g, b, a] = canvas.getImageData(0, 0, 1, 1).data
  return a === 0 ? [0, 0, 0, 0] : [r, g, b, a / 255]
}

/**
 * Goes up whenever the design tokens on <html> change (stores/theme.ts). Vue
 * doesn't see getComputedStyle, so measuring reads this to be run again.
 */
export const tokenChanges = ref(0)

/**
 * The concrete colour of any CSS colour value, var() and names included, or
 * null if it isn't a colour or can't be measured here (no browser).
 */
export function resolveRgba(
  value: string | null | undefined,
  within: Element | null = globalThis.document?.body ?? null,
): Rgba | null {
  // Read, so that a computed or render that measures a var() runs again when the tokens change
  void tokenChanges.value
  if (typeof value !== 'string' || !value.trim()) return null
  const direct = parseRgba(value)
  if (direct) return direct
  if (!within || !isCssColour(value)) return null
  // background-color, not color: color is inherited, so a var() that isn't
  // set would measure as the text colour around it, while a background with
  // it paints nothing.
  const probe = document.createElement('span')
  probe.style.backgroundColor = value.trim()
  if (!probe.style.backgroundColor) return null
  within.appendChild(probe)
  const computed = getComputedStyle(probe).backgroundColor
  probe.remove()
  return parseRgba(computed) ?? (computed ? paint(computed) : null)
}

/** `top` painted over `under`. */
export function over(top: Rgba, under: Rgba): Rgba {
  const a = top[3]
  return [
    top[0] * a + under[0] * (1 - a),
    top[1] * a + under[1] * (1 - a),
    top[2] * a + under[2] * (1 - a),
    1,
  ]
}

/** WCAG contrast of two opaque colours. */
export function contrast(a: Rgba, b: Rgba): number {
  const la = relativeLuminance(a[0], a[1], a[2])
  const lb = relativeLuminance(b[0], b[1], b[2])
  return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05)
}

/** Light text for dark fills. A constant rather than a token: in dark mode no token stays white. */
export const LIGHT_TEXT = '#ffffff'
/** Dark text for light fills, and the safe choice when a fill can't be measured. */
export const INK_TEXT = 'var(--b-ink)'

/** For the few mid fills on which neither reaches 4.5:1; black always does (at least 4.58:1). */
export const BLACK_TEXT = '#000000'

/** Turns a colour value into a concrete colour; injectable for tests. */
export type Resolve = (value: string) => Rgba | null
const inBrowser: Resolve = v => resolveRgba(v)
const WHITE: Rgba = [255, 255, 255, 1]

/**
 * The text colour that reads best on `fill`, which sits on `surface`: light or
 * ink, whichever contrasts more (black where neither reaches 4.5:1). Alpha in
 * the fill is composited over the surface first. When the fill can't be measured, ink: never light text on a
 * colour nobody checked.
 */
export function textOn(
  fill: string | null | undefined,
  surface: string,
  resolve: Resolve = inBrowser,
): string {
  const bg = fill ? resolve(fill) : null
  const light = resolve(LIGHT_TEXT)
  const ink = resolve(INK_TEXT)
  if (!bg || !light || !ink) return INK_TEXT
  const seen = over(bg, over(resolve(surface) ?? WHITE, WHITE))
  const onLight = contrast(light, seen)
  const onInk = contrast(over(ink, seen), seen)
  if (Math.max(onLight, onInk) < 4.5)
    return onLight > contrast([0, 0, 0, 1], seen) ? LIGHT_TEXT : BLACK_TEXT
  return onLight > onInk ? LIGHT_TEXT : INK_TEXT
}

/**
 * The colour itself, for text on `surface`, when it reaches 4.5:1 there; else
 * ink: a pale, transparent or unmeasurable colour would leave the text unread.
 * `tint` is for text on a wash of its own colour, as on Vuetify's tonal chips:
 * the colour at that opacity over the surface.
 */
export function readableOn(
  colour: string | null | undefined,
  surface: string,
  tint = 0,
  resolve: Resolve = inBrowser,
): string {
  if (!colour) return INK_TEXT
  const fg = resolve(colour)
  const bg = resolve(surface)
  if (!fg || !bg) return INK_TEXT
  const under = over([fg[0], fg[1], fg[2], fg[3] * tint], over(bg, WHITE))
  return contrast(over(fg, under), under) >= 4.5 ? colour : INK_TEXT
}
