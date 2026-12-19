import { contrastRatio, wcagLevel, parseRgb } from './wcagContrast'
import type { WcagLevel } from './wcagContrast'
import type { HeroProps } from '@/types/blocks/hero'

export type ContrastSource = 'element' | 'hero' | 'fallback'

export interface ContrastResult {
  /** Raw WCAG contrast ratio (1–21). null if the text color couldn't be parsed. */
  ratio: number | null
  /** Highest WCAG level achieved. null if ratio is null. */
  level: WcagLevel | null
  /** The background color string that was used for the calculation. */
  background: string
  /**
   * True when the background is an estimate (gradient first-stop, image/video overlay).
   * The UI should prefix the ratio display with "~".
   */
  approximate: boolean
  /** Which tier supplied the background. */
  source: ContrastSource
}

// ── Internal helpers ──────────────────────────────────────────────────────────

/**
 * Extract the first colour stop from a CSS gradient string, e.g.
 * "linear-gradient(135deg, #ff0000 0%, #0000ff 100%)" → "#ff0000"
 * Returns null if no colour can be found.
 */
function _firstGradientStop(gradient: string): string | null {
  // Match the first hex or rgb/hsl token after the opening paren + optional direction
  const m = gradient.match(/(#[0-9a-fA-F]{3,8}|rgba?\([^)]+\)|hsla?\([^)]+\))/)
  return m ? m[1] : null
}

/**
 * Blend overlayColor at overlayOpacity (0–100) onto a base colour.
 * Both must be parseable; returns the blended hex or null.
 */
function _applyOverlay(
  base: [number, number, number],
  overlayColor: string,
  overlayOpacity: number,
): string | null {
  const ov = parseRgb(overlayColor)
  if (!ov) return null
  const a = Math.max(0, Math.min(1, overlayOpacity / 100))
  const r = Math.round(base[0] * (1 - a) + ov[0] * a)
  const g = Math.round(base[1] * (1 - a) + ov[1] * a)
  const b = Math.round(base[2] * (1 - a) + ov[2] * a)
  return `rgb(${r},${g},${b})`
}

// ── Public API ────────────────────────────────────────────────────────────────

const FALLBACK_BG = '#ffffff'

/**
 * Resolve the effective contrast for text rendered inside a Hero block.
 *
 * Resolution order (first match wins):
 *   1. `overrideBg`  — explicit manual override from the user
 *   2. `elementBg`   — the element's own `appearance.background` (exact)
 *   3. Hero background derived from `heroProps.bgType` (may be approximate)
 *   4. White (#ffffff) fallback
 *
 * @param textColor   CSS colour string for the text
 * @param heroProps   The hero block's props (used for tier-3 derivation)
 * @param elementBg   Optional element-level background (tier-2)
 * @param overrideBg  Optional manual override colour (tier-1)
 * @param isLargeText Pass true for text ≥ 18pt / 14pt bold
 */
export function resolveTextContrast(
  textColor: string,
  heroProps: HeroProps | undefined,
  elementBg?: string,
  overrideBg?: string,
  isLargeText = false,
): ContrastResult {
  function _result(bg: string, approximate: boolean, source: ContrastSource): ContrastResult {
    const ratio = contrastRatio(textColor, bg)
    return {
      ratio,
      level: ratio != null ? wcagLevel(ratio, isLargeText) : null,
      background: bg,
      approximate,
      source,
    }
  }

  // Tier 1 — manual override
  if (overrideBg && parseRgb(overrideBg)) {
    return _result(overrideBg, false, 'element')
  }

  // Tier 2 — element's own background
  if (elementBg && parseRgb(elementBg)) {
    return _result(elementBg, false, 'element')
  }

  // Tier 3 — derive from hero background (skipped when heroProps is absent)
  if (!heroProps) return _result(FALLBACK_BG, false, 'fallback')
  const { bgType, bgGradientStops, bgGradient, overlayColor, overlayOpacity } = heroProps

  if (bgType === 'solid') {
    // Solid heroes store their colour in bgGradientStops[0] or bgGradient as a plain colour
    const stop0 = bgGradientStops?.[0]?.color
    if (stop0 && parseRgb(stop0)) return _result(stop0, false, 'hero')
    if (bgGradient && parseRgb(bgGradient)) return _result(bgGradient, false, 'hero')
  }

  if (bgType === 'gradient') {
    const stop0 = bgGradientStops?.[0]?.color
    if (stop0 && parseRgb(stop0)) return _result(stop0, true, 'hero')
    const parsed = bgGradient ? _firstGradientStop(bgGradient) : null
    if (parsed && parseRgb(parsed)) return _result(parsed, true, 'hero')
  }

  if (bgType === 'image' || bgType === 'video') {
    // Best we can do is use the overlay applied on top of a mid-grey assumption
    const baseRgb: [number, number, number] = [128, 128, 128]
    if (overlayColor && overlayOpacity != null) {
      const blended = _applyOverlay(baseRgb, overlayColor, overlayOpacity)
      if (blended) return _result(blended, true, 'hero')
    }
    // No overlay — flag as approximate against dark background (common pattern)
    return _result('#1a1a1a', true, 'hero')
  }

  // Tier 4 — white fallback
  return _result(FALLBACK_BG, false, 'fallback')
}
