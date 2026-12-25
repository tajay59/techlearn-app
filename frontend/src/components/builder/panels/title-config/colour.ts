// A title's colour is one CSS value; the panel shows it as a colour and an opacity.

/** What the pickers show while a title takes the page's own text colour: the light mode's ink. */
export const INHERITED_TEXT = '#0e1116'

export function colorToBaseHex(color?: string): string {
  if (!color) return INHERITED_TEXT
  if (color.startsWith('#')) return color.slice(0, 7)
  const m = color.match(/rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)/)
  if (!m) return color
  return `#${m
    .slice(1, 4)
    .map(n => parseInt(n).toString(16).padStart(2, '0'))
    .join('')}`
}

/** The opacity in percent. */
export function opacityOf(color = ''): number {
  const m = color.match(/rgba\(\s*\d+\s*,\s*\d+\s*,\s*\d+\s*,\s*([\d.]+)\s*\)/)
  if (m) return Math.round(parseFloat(m[1]) * 100)
  if (/^#[0-9a-fA-F]{8}$/.test(color)) {
    return Math.round((parseInt(color.slice(7, 9), 16) / 255) * 100)
  }
  return 100
}

export function applyColorOpacity(color: string, percent: number): string {
  const hex = colorToBaseHex(color)
  if (percent >= 100) return hex
  const [r, g, b] = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16))
  return `rgba(${r}, ${g}, ${b}, ${(percent / 100).toFixed(2)})`
}
