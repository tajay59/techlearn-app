import { expect, type Locator, type Page } from '@playwright/test'

// A tutorial as its reader has it.

export const block = (page: Page, id: string): Locator => page.locator(`[data-block-id="${id}"]`)

export const progress = (page: Page): Locator =>
  page.getByRole('progressbar', { name: /^Reading progress/ })

export async function openTutorial(
  page: Page,
  { slug, title }: { slug: string; title: string },
): Promise<void> {
  await page.goto(`/tutorial/${slug}`)
  await expect(page.getByRole('heading', { level: 1, name: title })).toBeVisible()
}

/** Read a tutorial of ten long parts as far as this one, and say how much of it
 *  that is, in per cent. */
export async function readTo(
  page: Page,
  tutorial: { slug: string; title: string },
  part: number,
): Promise<number> {
  await openTutorial(page, tutorial)
  for (let n = 2; n <= part; n++) await block(page, `part-${n}`).scrollIntoViewIfNeeded()
  const read = async () => Number(await progress(page).getAttribute('aria-valuenow'))
  await expect.poll(read).toBeGreaterThanOrEqual(part * 10)
  return read()
}
