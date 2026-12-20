// Track colours are chosen by admins for fills, and some are too light to read
// as text. These helpers darken a colour until it passes WCAG AA (4.5:1).

import { contrastRatio, parseRgb } from '@/utils/wcagContrast'

const PAGE = [248, 249, 251]  // --b-surface, the darkest background these labels sit on
const css = (c: number[]) => `rgb(${c.map(Math.round).join(', ')})`

/** The colour for text on a card, on the page, or on a pale tint of itself (`${hex}18`). */
export function readable(color: string): string {
  const base = parseRgb(color)
  if (!base) return color
  const tint = css(base.map((c, i) => c * 0.1 + PAGE[i] * 0.9))
  let k = 1
  while (k > 0 && (contrastRatio(css(base.map(c => c * k)), tint) ?? 21) < 4.6) k -= 0.02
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
