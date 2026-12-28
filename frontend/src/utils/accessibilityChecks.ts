import { opacityOf } from '@/components/builder/panels/title-config/colour'
import type { AnyBlock } from '@/types/tutorial'
import { contrastRatio, parseRgb, wcagLevel, type WcagLevel } from './wcagContrast'

export interface ContrastResult {
  /** WCAG contrast ratio (1 to 21), or null if it can't be measured. */
  ratio: number | null
  level: WcagLevel | null
  /** The colour behind the text that the ratio is for. */
  background: string
  /** There are several colours behind the text; this is the worst of them. */
  worst: boolean
  source: 'manual' | 'text' | 'block' | 'picture' | 'page'
}

type Rgb = [number, number, number]

const PAGE = '#ffffff'
const COLOURS = /#[0-9a-f]{3,8}\b|(?:rgb|hsl)a?\([^)]+\)/gi

/** The value of a theme colour such as `var(--hero-bg)`, on this page. */
function themeValue(css: string): string {
  const name = /^var\((--[\w-]+)\)$/.exec(css.trim())?.[1]
  return name ? getComputedStyle(document.documentElement).getPropertyValue(name).trim() : css
}

const hex = (rgb: Rgb) => `#${rgb.map(n => Math.round(n).toString(16).padStart(2, '0')).join('')}`

/** `over` at a strength of 0 to 1 on `under`. */
function blend(over: string, strength: number, under: string): string | null {
  const [a, b] = [parseRgb(over), parseRgb(under)]
  if (!a || !b) return null
  const share = Math.max(0, Math.min(1, strength))
  return hex(a.map((n, i) => n * share + b[i] * (1 - share)) as Rgb)
}

/** A colour as it looks on `under`, which shows through a see-through one. */
const seen = (colour: string, under: string) => blend(colour, opacityOf(colour) / 100, under)

/** The colours that can be behind a block's text; none if nobody can tell. */
function behind(block: AnyBlock | undefined): Pick<ContrastResult, 'source'> & { all: string[] } {
  const props = (block?.props ?? {}) as Record<string, unknown>
  const style = (block?.style ?? {}) as Record<string, unknown>
  const text = (v: unknown) => (typeof v === 'string' ? v : '')

  // The hero and the section heading keep their picture and gradient in their
  // settings, the other blocks in their style.
  const own = block?.type === 'hero' || block?.type === 'section_heading'
  const type = own ? text(props.bgType) : ''
  let colour = text(style.backgroundColor)
  let gradient = own ? text(props.bgGradient) : text(style.backgroundImage)
  let picture = own
    ? type === 'image' || type === 'video' || (!type && !colour && !gradient && !!props.bgImage)
    : gradient.includes('url(')
  if (type === 'solid' || (own && !type && colour)) gradient = ''
  if (type === 'gradient') picture = false

  if (picture) {
    const over = own ? props.overlayColor : props._overlayColor
    const strength = own ? props.overlayOpacity : props._overlayOpacity
    if (!over && !strength) return { source: 'picture', all: [] }
    // The picture may be white or black at any place
    const at = (under: string) => blend(text(over) || 'black', Number(strength ?? 0.4), under)
    return { source: 'picture', all: [at('#ffffff'), at('#000000')].filter(c => c !== null) }
  }
  const stops = gradient.match(COLOURS)
  if (stops) {
    return { source: 'block', all: stops.map(c => seen(c, PAGE)).filter(c => c !== null) }
  }
  if (!colour && block?.type === 'hero') colour = 'var(--hero-bg)'
  if (!colour || colour === 'transparent') return { source: 'page', all: [PAGE] }
  const solid = themeValue(colour)
  const flat = (solid.match(COLOURS) ?? [solid]).map(c => seen(c, PAGE))
  return { source: 'block', all: flat.filter(c => c !== null) }
}

/**
 * How well a block's text can be read on what is behind it: `overrideBg`, then
 * the text's own background, then the block's, then the white page.
 */
export function resolveTextContrast(
  textColor: string,
  block: AnyBlock | undefined,
  elementBg?: string,
  overrideBg?: string,
  isLargeText = false,
): ContrastResult {
  const found = behind(block)
  const box = elementBg && elementBg !== 'transparent' ? elementBg : ''
  const manual = overrideBg && parseRgb(overrideBg) ? overrideBg : ''
  const all = manual
    ? [manual]
    : box
      ? (found.all.length ? found.all : [PAGE]).map(c => seen(box, c)).filter(c => c !== null)
      : found.all
  const source = manual ? 'manual' : box ? 'text' : found.source

  let result: ContrastResult = {
    ratio: null,
    level: null,
    background: all[0] ?? PAGE,
    worst: new Set(all).size > 1,
    source,
  }
  for (const background of all) {
    const text = seen(textColor, background)
    const ratio = text && contrastRatio(text, background)
    if (ratio && (result.ratio === null || ratio < result.ratio))
      result = { ...result, ratio, level: wcagLevel(ratio, isLargeText), background }
  }
  return result
}
