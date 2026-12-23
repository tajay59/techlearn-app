import { AxeBuilder } from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'
import list from '../a11y-known.json' with { type: 'json' }

/** A fault allowed for now, and the finding it waits for (Design Brief, DES-…). */
interface KnownFault {
  page: string
  rule: string
  finding: string
}
const known: KnownFault[] = list

// WCAG 2.1, levels A and AA (Test Strategy TD-3).
const RULES = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']

/** The type of the note each check leaves for summary-reporter.ts. */
export const A11Y_NOTE = 'accessibility'

/**
 * Check what the page shows now with axe. `name` is what a11y-known.json calls
 * the page or dialog. A fault that isn't on that list fails the test; one that
 * is on it and no longer occurs fails the run (summary-reporter.ts).
 */
export async function expectAccessible(page: Page, name: string): Promise<void> {
  // Something still fading in or loading is neither the page's real contrast
  // nor its real content.
  await expect(page.locator('.v-skeleton-loader, .p-skeleton')).toHaveCount(0)
  await page.evaluate(async () => {
    await document.fonts.ready
    const ending = document
      .getAnimations()
      .filter(a => a.effect?.getComputedTiming().endTime !== Infinity)
    await Promise.allSettled(ending.map(a => a.finished))
    // The sign-in pages fade their parts in with a script, which sets the
    // opacity on each part and so isn't among the animations above. A part that
    // stays see-through isn't an entrance: go on after two seconds.
    const fading = () =>
      [...document.querySelectorAll<HTMLElement>('[style*="opacity"]')].some(
        e => Number(e.style.opacity || 1) < 1,
      )
    const start = performance.now()
    while (fading() && performance.now() - start < 2_000)
      await new Promise(done => requestAnimationFrame(done))
  })
  const { violations } = await new AxeBuilder({ page })
    .withTags(RULES)
    // Pages of other sites (videos, simulations), which the tests don't load.
    .exclude('iframe[src^="http"]')
    .analyze()

  const allowed = known.filter(k => k.page === name).map(k => k.rule)
  const seen = violations.map(v => v.id)
  test.info().annotations.push({
    type: A11Y_NOTE,
    description: JSON.stringify({ page: name, rules: seen }),
  })
  const fresh = violations
    .filter(v => !allowed.includes(v.id))
    .map(v => ({
      rule: v.id,
      impact: v.impact,
      help: v.help,
      where: v.nodes.slice(0, 5).map(n => `${n.target.join(' ')}  ${n.html.slice(0, 160)}`),
      count: v.nodes.length,
    }))
  expect
    .soft(fresh, `accessibility faults on "${name}" that a11y-known.json doesn't list`)
    .toEqual([])
}
