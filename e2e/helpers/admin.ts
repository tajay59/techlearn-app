import { expect, type Locator, type Page } from '@playwright/test'

/** Change the brand colour in Admin › Theme. It is the whole site's, so the
 *  test puts the old theme back. */
export async function setBrandColour(page: Page, hex: string): Promise<void> {
  await page.goto('/admin/theme')
  const section = page.locator('section').filter({ hasText: 'Primary colour' })
  const box = section.getByRole('textbox').first() // the HEX box, not tied to its name (DES-17)
  await expect(box).toHaveValue(/^#/)
  await box.fill(hex)
  await box.press('Tab')
  await page.getByRole('button', { name: 'Save', exact: true }).click()
  await expect(page.getByText(/Theme saved/)).toBeVisible()
}

/** Admin › Asset library. */
export class AssetLibrary {
  readonly page: Page
  /** The details of the file that is open. */
  readonly details: Locator

  constructor(page: Page) {
    this.page = page
    this.details = page
      .getByText('File info', { exact: true })
      .locator('xpath=ancestor::*[.//button[@title="Close (Esc)"]][1]')
  }

  /** Open the library and look for a name, or part of one. */
  static async open(page: Page, name = ''): Promise<AssetLibrary> {
    await page.goto('/admin/assets')
    const library = new AssetLibrary(page)
    await expect(page.getByRole('heading', { level: 1, name: 'Asset library' })).toBeVisible()
    if (name) await library.search(name)
    return library
  }

  async search(name: string): Promise<void> {
    const found = this.page.waitForResponse(r => {
      const { pathname, searchParams } = new URL(r.url())
      return pathname === '/api/v1/assets' && searchParams.get('q') === name
    })
    await this.page.getByPlaceholder('Search by name…').fill(name)
    await found
  }

  /** The names of the files in the list, in order. */
  names(): Promise<string[]> {
    return this.page
      .getByRole('main')
      .locator('p[title]')
      .evaluateAll(names => names.map(n => n.textContent!.trim()))
  }

  /** One file in the list, with its buttons. */
  file(name: string): Locator {
    return this.page
      .getByRole('main')
      .getByTitle(name, { exact: true })
      .locator('xpath=ancestor::*[.//button[@title="View details"]][1]')
  }

  /** Open a file's details, and wait until they are up to date: what is changed
   *  sooner is shown as it was before (TPF-20). */
  async view(name: string): Promise<void> {
    const answered = this.page.waitForResponse(
      r => /\/api\/v1\/assets\/[\w-]+$/.test(r.url()) && r.request().method() === 'GET',
    )
    await this.press(name, 'View details')
    await (await answered).finished()
    await expect(this.details).toBeVisible()
  }

  /** Press one of the buttons of a file in the list. */
  async press(name: string, button: string): Promise<void> {
    await this.file(name).hover()
    await this.file(name).getByTitle(button, { exact: true }).click()
  }

  async openTrash(): Promise<void> {
    await this.page.getByRole('button', { name: 'Trash' }).click()
    await expect(this.page.getByText(/purged after 7 days|Trash is empty/)).toBeVisible()
  }

  /** The row of a file in the trash. */
  inTrash(name: string): Locator {
    return this.page.getByRole('row').filter({ has: this.page.getByTitle(name, { exact: true }) })
  }
}
