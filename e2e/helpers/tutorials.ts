import { expect, type Page } from '@playwright/test'
import type { Api } from './api.ts'
import { unique } from './env.ts'

export interface Tutorial {
  id: string
  slug: string
  title: string
  status: string
}

/** One block of a page tree, as the builder saves it. */
export interface Block {
  id: string
  type: string
  props: Record<string, unknown>
  visible?: boolean
}

export const paragraph = (id: string, text: string): Block => ({
  id,
  type: 'paragraph',
  props: { text, alignment: 'left' },
})

/** A page tree with the blocks one under another. */
export const pageTree = (blocks: Block[]) => ({
  schema_version: '1.8',
  layout: blocks.map((b, i) => ({
    grid: { x: 0, y: i * 4, w: 12, h: 4 },
    display_order: i,
    visible: true,
    children: [],
    ...b,
  })),
})

/** Save a new version through the API, holding the lock only meanwhile. */
export async function savePage(api: Api, id: string, blocks: Block[]): Promise<void> {
  await api.post(`/tutorials/${id}/lock/acquire`)
  try {
    await api.put(`/tutorials/${id}/page-tree`, { ...pageTree(blocks), _save_type: 'manual' })
  } finally {
    await api.delete(`/tutorials/${id}/lock/release`)
  }
}

// The way from a draft to each status; an admin may take every step but the first.
const STEPS = ['submit', 'approve', 'publish']
const STATUS_AFTER = ['draft', 'in_review', 'approved', 'published']
export type Status = 'draft' | 'in_review' | 'approved' | 'published'

/** Take a saved draft of this author's to a status, through the API. */
export async function takeTo(author: Api, admin: Api, id: string, status: Status): Promise<void> {
  for (const step of STEPS.slice(0, STATUS_AFTER.indexOf(status)))
    await (step === 'submit' ? author : admin).post(`/tutorials/${id}/${step}`)
}

/** A new tutorial with a page, made through the API. The `tutorial` fixture in
 *  test.ts calls this, and deletes the tutorial after the test. */
export async function createTutorial(
  author: Api,
  admin: Api,
  {
    name = 'Test tutorial',
    blocks = [paragraph('text', 'First version.')],
    status = 'draft',
  }: {
    name?: string
    blocks?: Block[]
    status?: Status
  } = {},
): Promise<Tutorial> {
  const title = `${name} ${unique()}`
  const made = await author.post<Tutorial>('/tutorials', { title, description: `About ${title}.` })
  await savePage(author, made.id, blocks)
  await takeTo(author, admin, made.id, status)
  return { ...made, status }
}

/** The tutorial's row in a list on the Dashboard. */
export const dashboardRow = (page: Page, title: string) =>
  page
    .getByText(title, { exact: true })
    .locator('xpath=ancestor::div[.//button[@title="Open in builder"]][1]')

/** What a signed-out reader gets at the tutorial's address, once it shows `text`. */
export async function expectReaderSees(page: Page, slug: string, text: string): Promise<void> {
  await page.goto(`/tutorial/${slug}`)
  await expect(page.getByRole('main').last()).toContainText(text)
}

/** Search for the words until the tutorial is there (or not): the index follows
 *  the change by a moment. */
export async function expectSearch(
  page: Page,
  words: string,
  title: string,
  found: boolean,
): Promise<void> {
  await expect(async () => {
    const answered = page.waitForResponse(r =>
      new URL(r.url()).pathname.startsWith('/api/v1/search'),
    )
    await page.goto(`/search?q=${encodeURIComponent(words)}`)
    await answered
    const hit = page.getByRole('heading', { level: 2, name: title })
    await expect(hit).toHaveCount(found ? 1 : 0, { timeout: 2_000 })
  }).toPass({ timeout: 30_000 })
}
