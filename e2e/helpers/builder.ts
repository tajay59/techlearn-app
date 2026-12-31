import { expect, type Locator, type Page } from '@playwright/test'
import type { UploadFile } from './files.ts'

/** The builder's screen, as an author uses it. */
export class Builder {
  readonly page: Page
  readonly bar: Locator
  readonly palette: Locator
  /** The settings of one block, on the right. */
  readonly drawer: Locator
  /** The blocks on the page, in order. */
  readonly blocks: Locator
  readonly undo: Locator
  readonly redo: Locator
  /** The list of versions, on the right. */
  readonly versions: Locator
  /** Says that the last change is only in this browser. */
  readonly onlyHere: Locator
  /** Says so after a save that failed, until one succeeds. */
  readonly saveFailed: Locator

  constructor(page: Page) {
    this.page = page
    this.bar = page.locator('.builder-shell > header')
    this.palette = page.getByRole('navigation').filter({ hasText: 'Components' })
    this.drawer = page.getByRole('dialog', { name: /settings$/ })
    this.blocks = page.locator('.block-row')
    this.undo = this.bar.getByRole('button', { name: /^Undo/ })
    this.redo = this.bar.getByRole('button', { name: /^Redo/ })
    this.versions = page.getByRole('complementary').filter({ hasText: 'Version History' })
    this.onlyHere = this.bar.getByText(/^Unsaved/)
    this.saveFailed = this.bar.getByText('Save failed: try again')
  }

  /** Open a tutorial and wait until it can be changed. */
  static async open(page: Page, id: string): Promise<Builder> {
    await page.goto(`/builder/${id}`)
    const builder = new Builder(page)
    await builder.ready()
    return builder
  }

  async ready(): Promise<void> {
    // The bar first: until it is there, nothing says "Opening builder…" yet. That
    // message then lies over a page that is still empty.
    const save = this.bar.getByRole('button', { name: 'Save', exact: true })
    await expect(save).toBeVisible({ timeout: 30_000 })
    await expect(this.page.getByText('Opening builder…')).toHaveCount(0, { timeout: 30_000 })
    const empty = this.page.getByText('Click a component from the left panel to add it')
    await expect(this.blocks.or(empty).first()).toBeVisible()
  }

  /** Add a block from the palette, with none or the last one selected; it goes
   *  to the end of the page. */
  async add(group: string, name: string): Promise<Locator> {
    const before = await this.blocks.count()
    const item = this.palette.getByText(name, { exact: true })
    if (!(await item.isVisible())) await this.palette.getByText(group, { exact: true }).click()
    await item.click()
    await expect(this.blocks).toHaveCount(before + 1)
    return this.blocks.nth(before)
  }

  /** Open a block's settings. */
  async edit(block: Locator): Promise<Locator> {
    await this.closeDrawer()
    await block.hover()
    await block.getByTitle('Edit block').click()
    await expect(this.drawer.getByText('Properties', { exact: true })).toBeVisible()
    return this.drawer
  }

  async closeDrawer(): Promise<void> {
    const close = this.drawer.getByTitle('Close', { exact: true })
    if (await close.isVisible()) {
      await close.click()
      await expect(close).toBeHidden()
    }
  }

  /** Open a section of the settings, unless it is open already. */
  async section(name: string): Promise<void> {
    const button = this.drawer.getByRole('button', { name, exact: true })
    if ((await button.getAttribute('aria-expanded')) !== 'true') await button.click()
    await expect(button).toHaveAttribute('aria-expanded', 'true')
  }

  /** The box with this name in the settings, in sight. A colour has two: this is
   *  its text, not the swatch beside it. */
  field(name: string): Locator {
    return this.drawer
      .getByRole('textbox', { name, exact: true })
      .or(this.drawer.getByRole('spinbutton', { name, exact: true }))
      .filter({ visible: true })
      .first()
  }

  /** The button in the heading's own section of the settings, such as "Add". */
  sectionButton(heading: RegExp, name: string): Locator {
    return this.drawer
      .getByRole('button', { name: heading })
      .locator(`xpath=following::button[normalize-space()="${name}"][1]`)
  }

  /** Fill the box with this placeholder: the last one in sight, which is the
   *  one of the item just added. */
  async fill(placeholder: string | RegExp, text: string): Promise<void> {
    const box = this.drawer.getByPlaceholder(placeholder).filter({ visible: true }).last()
    await box.fill(text)
  }

  /** Open the asset library from a block's settings, or from the top bar. */
  async openLibrary(open = this.bar.getByTitle('Asset library')): Promise<Locator> {
    await open.click()
    const library = this.page.getByRole('dialog', { name: 'Asset library' })
    await expect(library.getByRole('button', { name: 'Upload', exact: true })).toBeVisible()
    return library
  }

  /** Upload a file in the asset library, opened from the settings, and choose it. */
  async upload(open: Locator, file: string | UploadFile): Promise<void> {
    const library = await this.openLibrary(open)
    await library.locator('input[type="file"]').setInputFiles(file)
    const select = library.getByRole('button', { name: 'Select', exact: true })
    // A video can be chosen once it is converted.
    await expect(select).toBeEnabled({ timeout: 90_000 })
    await select.click()
    await expect(library).toHaveCount(0)
  }

  /** Show the page as readers get it, on a computer or a phone, or edit again. */
  async mode(name: 'edit' | 'preview' | 'mobile'): Promise<void> {
    await this.closeDrawer()
    await this.bar.getByRole('button', { name, exact: true }).click()
  }

  /** Save, and wait for the server to have it. */
  async save(): Promise<void> {
    await this.closeDrawer()
    const answered = this.page.waitForResponse(
      r => r.url().endsWith('/page-tree') && r.request().method() === 'PUT',
    )
    await this.bar.getByRole('button', { name: 'Save', exact: true }).click()
    const answer = await answered
    expect(answer.status(), await answer.text()).toBe(200)
    await expect(this.bar.getByText('Saved', { exact: true })).toBeVisible()
  }

  /** Open the list of versions, and wait until it has the newest one. */
  async openVersions(newest: number): Promise<void> {
    await this.closeDrawer()
    await this.bar.getByRole('button', { name: 'Version history' }).click()
    await expect(this.versions.getByText(`v${newest}`, { exact: true })).toBeVisible()
  }

  /** The numbers of the listed versions, from the top. */
  async listedVersions(): Promise<string[]> {
    return this.versions.getByText(/^v\d+$/).allTextContents()
  }

  /** One version in the list, with its buttons. */
  version(n: number): Locator {
    return this.versions
      .getByText(`v${n}`, { exact: true })
      .locator('xpath=ancestor::*[.//button[normalize-space()="Restore"]][1]')
  }

  /** Open one of the tabs of a block's settings: its text, or the box around it. */
  async tab(name: 'Component' | 'Container'): Promise<void> {
    await this.drawer.getByRole('tab', { name, exact: true }).click()
  }
}
