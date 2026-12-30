// J-9: work that isn't saved yet: undo it, see that it isn't saved, and get it
// back after a crash. The cases are in docs/testing/cases/builder.md.
import { expectAccessible } from '../helpers/a11y.ts'
import { Builder } from '../helpers/builder.ts'
import { expect, test } from '../helpers/test.ts'
import { paragraph } from '../helpers/tutorials.ts'

const TEXT = 'Write your content here…'

test('TC-BLD-12 Undo and redo with buttons and keys', async ({
  newPerson,
  newTutorial,
  openAs,
}) => {
  test.slow()
  const author = await newPerson('author')
  const made = await newTutorial(author.api, { blocks: [paragraph('here', 'Always here.')] })
  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  await expect(builder.undo).toBeDisabled()

  // What the page shows after none, one, two and all three changes.
  const steps = [
    ['Always here.'],
    ['Always here.', 'Your paragraph text here…'],
    ['Your paragraph text here…', 'Always here.'],
    ['New words.', 'Always here.'],
  ]
  const shows = async (n: number) => {
    await expect(builder.blocks).toHaveCount(steps[n].length)
    await expect(builder.blocks).toContainText(steps[n])
  }
  await builder.add('Content', 'Paragraph')
  await shows(1)
  await builder.blocks.nth(1).dragTo(builder.blocks.nth(0))
  await shows(2)
  await builder.edit(builder.blocks.first())
  await builder.fill(TEXT, 'New words.')
  await builder.closeDrawer()
  await shows(3)

  for (const n of [2, 1, 0]) {
    await builder.undo.click()
    await shows(n)
  }
  await expect(builder.undo).toBeDisabled()
  for (const n of [1, 2]) {
    await builder.redo.click()
    await shows(n)
  }

  // The keys, with the last clicked button still in focus and not a text field.
  const press = async (keys: string, n: number) => {
    await page.keyboard.press(`ControlOrMeta+${keys}`)
    await shows(n)
  }
  await press('y', 3)
  await expect(builder.redo).toBeDisabled()
  await press('z', 2)
  await press('z', 1)
  await press('z', 0)
  await press('Shift+Z', 1)
  await press('y', 2)

  // In a text field the keys belong to the field.
  await builder.edit(builder.blocks.nth(1))
  const field = builder.drawer.getByPlaceholder(TEXT)
  await field.press('ControlOrMeta+End')
  await field.pressSequentially(' More.')
  await expect(field).toHaveValue('Always here. More.')
  await field.press('ControlOrMeta+z')
  await expect(field).not.toHaveValue('Always here. More.')
  await expect(builder.blocks).toHaveCount(2)
  await expect(builder.blocks.first()).toContainText('Your paragraph text here…')

  // Fifty steps back, and no more.
  await builder.drawer.getByTitle('Delete block').click()
  await builder.edit(builder.blocks.first())
  for (let i = 0; i < 51; i++) await builder.drawer.getByTitle('Toggle visibility').click()
  await builder.closeDrawer()
  let undone = 0
  while (await builder.undo.isEnabled()) {
    await builder.undo.click()
    undone++
  }
  expect(undone).toBe(50)
})

test('TC-BLD-15 Unsaved changes are visible', async ({ newPerson, newTutorial, openAs }) => {
  const author = await newPerson('author')
  const made = await newTutorial(author.api)
  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  await builder.edit(builder.blocks.first())
  await builder.fill(TEXT, 'Saved words.')
  await builder.save()
  await builder.edit(builder.blocks.first())
  await builder.fill(TEXT, 'Words that are not saved.')
  await builder.closeDrawer()
  // It does say that something is only here, in words that sound like a save.
  await expect(builder.onlyHere).toBeVisible()
  await expect(builder.bar.getByText('Saved', { exact: true })).toHaveCount(0)
  test.fail(true, 'FLOW-9: nothing calls the changes unsaved, or warns of leaving them behind')
  await expect(builder.bar.getByText('Unsaved changes')).toBeVisible({ timeout: 3_000 })
  await builder.bar.getByRole('button', { name: 'Back to Dashboard' }).click()
  await expect(page.getByText(/only on this device|unsaved changes/i)).toBeVisible()
  await expect(page).toHaveURL(`/builder/${made.id}`)
})

test('TC-BLD-16 A failed save is reported', async ({ newPerson, newTutorial, openAs }) => {
  const author = await newPerson('author')
  const made = await newTutorial(author.api)
  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  await builder.edit(builder.blocks.first())
  await builder.fill(TEXT, 'Written without a connection.')
  await builder.closeDrawer()
  await page.context().setOffline(true)
  await builder.bar.getByRole('button', { name: 'Save', exact: true }).click()
  const message = page.getByRole('alert').filter({ hasText: 'Not saved' })
  await expect(message).toBeVisible()
  const said = await message.textContent()
  await expect(builder.blocks.first()).toContainText('Written without a connection.')
  await expect(builder.onlyHere).toBeVisible()

  await page.context().setOffline(false)
  await builder.save()
  await page.reload()
  await builder.ready()
  await expect(builder.blocks.first()).toContainText('Written without a connection.')
  test.fail(true, 'FLOW-9: the message doesn’t say that the changes are still on this device')
  expect(said).toMatch(/still .*(device|browser|here)/i)
})

test('TC-BLD-17 Get unsaved work back after a crash', async ({
  newPerson,
  newTutorial,
  openAs,
}) => {
  const author = await newPerson('author')
  const made = await newTutorial(author.api)
  const context = (await openAs(author.session)).context()

  /** Change the page, close the tab without saving, and open the builder again. */
  const crash = async (text: string) => {
    const lost = await context.newPage()
    const before = await Builder.open(lost, made.id)
    await before.edit(before.blocks.first())
    await before.fill(TEXT, text)
    await expect(before.blocks.first()).toContainText(text)
    await expect(before.onlyHere).toBeVisible()
    await lost.close({ runBeforeUnload: false })
    const page = await context.newPage()
    await page.goto(`/builder/${made.id}`)
    await expect(page.getByRole('heading', { name: 'Unsaved local changes found' })).toBeVisible()
    await expect(page.getByText(/You have local edits from \d+[smh] ago/)).toBeVisible()
    return page
  }

  const page = await crash('Not saved, but not lost.')
  await expectAccessible(page, 'builder: recovery')
  await page.getByRole('button', { name: 'Resume local edits' }).click()
  const builder = new Builder(page)
  await builder.ready()
  await expect(builder.blocks.first()).toContainText('Not saved, but not lost.')
  await expect(builder.bar.getByText('Saved', { exact: true })).toHaveCount(0)
  await builder.save()
  await page.close()

  const again = await crash('Not wanted.')
  await again.getByRole('button', { name: 'Discard & load server version' }).click()
  const after = new Builder(again)
  await after.ready()
  await expect(after.blocks.first()).toContainText('Not saved, but not lost.')
  await again.reload()
  await after.ready()
  await expect(after.blocks.first()).toContainText('Not saved, but not lost.')
  await expect(again.getByRole('heading', { name: 'Unsaved local changes found' })).toHaveCount(0)
})
