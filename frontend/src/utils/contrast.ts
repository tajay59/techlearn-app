// Track colours are chosen by admins for fills, and some are too light to read
// as text. These helpers darken a colour until it passes WCAG AA (4.5:1).

import { contrastRatio, parseRgb } from '@/utils/wcagContrast'
import { INK_TEXT, over, resolveRgba } from '@/utils/cssColour'

const PAGE = [248, 249, 251]  // --b-surface, the darkest background these labels sit on
const css = (c: number[]) => `rgb(${c.map(Math.round).join(', ')})`

/** The colour for text on a card, on the page, or on a pale tint of itself (`${hex}18`). */
export function readable(color: string): string {
  // Measured as painted on the page, alpha included, where the browser can
  // (names, var()); a colour that can't be measured gives ink, never itself.
  const seen = resolveRgba(color)
  const base = seen ? over(seen, [PAGE[0], PAGE[1], PAGE[2], 1]).slice(0, 3) : parseRgb(color)
  if (!base) return INK_TEXT
  const tint = css(base.map((c, i) => c * 0.1 + PAGE[i] * 0.9))
  let k = 1
  while (k > 0 && (contrastRatio(css(base.map(c => c * k)), tint) ?? 0) < 4.6) k -= 0.02
  return css(base.map(c => c * k))
}

/** A cover background that white text can be read on. */
export function coverGradient(color: string): string {
  const c = readable(color)
  return `linear-gradient(135deg, ${c}, color-mix(in srgb, ${c} 82%, black))`
}

/** Text colour of a tutorial's difficulty label. */
export function difficultyText(difficulty: string): string {
  if (difficulty === 'beginner')     return '#15803d'
  if (difficulty === 'intermediate') return '#b45309'
  if (difficulty === 'advanced')     return '#c81e1e'
  return 'var(--b-muted)'
}
