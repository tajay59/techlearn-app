// ── Color parsing ─────────────────────────────────────────────────────────────

/** Parse any CSS color string to an [r, g, b] tuple (0-255), or null if unrecognised. */
export function parseRgb(css: string): [number, number, number] | null {
  const s = css.trim().toLowerCase()

  // #rgb / #rrggbb / #rrggbbaa
  const hex = s.match(/^#([0-9a-f]{3,8})$/)
  if (hex) {
    let h = hex[1]
    if (h.length === 3 || h.length === 4) {
      h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2]
    }
    return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)]
  }

  // rgb() / rgba()
  const rgb = s.match(/^rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)/)
  if (rgb) return [+rgb[1], +rgb[2], +rgb[3]]

  // rgb() modern syntax: rgb(r g b)
  const rgbMod = s.match(/^rgba?\(\s*(\d+)\s+(\d+)\s+(\d+)/)
  if (rgbMod) return [+rgbMod[1], +rgbMod[2], +rgbMod[3]]

  // hsl() / hsla()
  const hsl = s.match(/^hsla?\(\s*([\d.]+)\s*,\s*([\d.]+)%\s*,\s*([\d.]+)%/)
  if (hsl) return _hslToRgb(+hsl[1], +hsl[2] / 100, +hsl[3] / 100)

  // hsl() modern syntax: hsl(h s% l%)
  const hslMod = s.match(/^hsla?\(\s*([\d.]+)\s+([\d.]+)%\s+([\d.]+)%/)
  if (hslMod) return _hslToRgb(+hslMod[1], +hslMod[2] / 100, +hslMod[3] / 100)

  // Named colors — only the subset likely to appear in the builder
  const named: Record<string, [number, number, number]> = {
    white: [255, 255, 255],
    black: [0, 0, 0],
    red: [255, 0, 0],
    green: [0, 128, 0],
    blue: [0, 0, 255],
    transparent: [255, 255, 255],
  }
  return Object.prototype.hasOwnProperty.call(named, s) ? named[s] : null // not constructor, __proto__...
}

function _hslToRgb(h: number, s: number, l: number): [number, number, number] {
  const c = (1 - Math.abs(2 * l - 1)) * s
  const x = c * (1 - Math.abs(((h / 60) % 2) - 1))
  const m = l - c / 2
  let r = 0,
    g = 0,
    b = 0
  if (h < 60) {
    r = c
    g = x
  } else if (h < 120) {
    r = x
    g = c
  } else if (h < 180) {
    g = c
    b = x
  } else if (h < 240) {
    g = x
    b = c
  } else if (h < 300) {
    r = x
    b = c
  } else {
    r = c
    b = x
  }
  return [Math.round((r + m) * 255), Math.round((g + m) * 255), Math.round((b + m) * 255)]
}

// ── WCAG luminance & contrast ─────────────────────────────────────────────────

/** WCAG 2.1 relative luminance for a single 0-255 channel value. */
function _linearise(c8bit: number): number {
  const c = c8bit / 255
  return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4)
}

/** WCAG 2.1 relative luminance (0–1). */
export function relativeLuminance(r: number, g: number, b: number): number {
  return 0.2126 * _linearise(r) + 0.7152 * _linearise(g) + 0.0722 * _linearise(b)
}

/**
 * WCAG 2.1 contrast ratio between two CSS color strings.
 * Returns null if either color cannot be parsed.
 */
export function contrastRatio(fg: string, bg: string): number | null {
  const fgRgb = parseRgb(fg)
  const bgRgb = parseRgb(bg)
  if (!fgRgb || !bgRgb) return null

  const L1 = relativeLuminance(...fgRgb)
  const L2 = relativeLuminance(...bgRgb)
  const lighter = Math.max(L1, L2)
  const darker = Math.min(L1, L2)
  return (lighter + 0.05) / (darker + 0.05)
}

// ── WCAG level classification ─────────────────────────────────────────────────

export type WcagLevel = 'AAA' | 'AA' | 'fail'

/**
 * Returns the highest WCAG 2.1 level the ratio satisfies.
 * @param ratio      - contrast ratio (from contrastRatio())
 * @param isLargeText - true for text ≥ 18pt / 14pt bold (lowers thresholds)
 */
export function wcagLevel(ratio: number, isLargeText = false): WcagLevel {
  const aa = isLargeText ? 3.0 : 4.5
  const aaa = isLargeText ? 4.5 : 7.0
  if (ratio >= aaa) return 'AAA'
  if (ratio >= aa) return 'AA'
  return 'fail'
}
