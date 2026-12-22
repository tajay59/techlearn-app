import { describe, expect, it } from 'vitest'
import { readable } from './contrast'
import { parseRgb, contrastRatio } from './wcagContrast'

describe('readable', () => {
  it('darkens a pale colour until it passes 4.5:1 on its tint', () => {
    const out = readable('#ffff00')
    expect(parseRgb(out)).not.toBeNull()
    expect(contrastRatio(out, '#f8f9fb')!).toBeGreaterThanOrEqual(4.5)
  })

  it('reads colour names', () => {
    expect(contrastRatio(readable('gold'), '#f8f9fb')!).toBeGreaterThanOrEqual(4.5)
  })

  it('gives ink, not the value itself, for a colour it cannot measure', () => {
    expect(readable('nonsense')).toBe('var(--b-ink)')
  })

  it('gives ink, without throwing, for names found on Object.prototype', () => {
    for (const key of ['constructor', '__proto__', 'toString', 'hasOwnProperty', 'valueOf'])
      expect(readable(key), key).toBe('var(--b-ink)')
  })
})
