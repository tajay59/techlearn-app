// J-7: one person edits a tutorial at a time. The cases are in
// docs/testing/cases/ (builder, admin, notifications).
import { expectAccessible } from '../helpers/a11y.ts'
import { Builder } from '../helpers/builder.ts'
import { inWebKit } from '../helpers/env.ts'
import { expect, test, type Page } from '../helpers/test.ts'

/** The clock the builder renews its lock by, which the test moves on. */
const FIVE_MINUTES = 5 * 60_000

const locked = (page: Page) => page.getByRole('heading', { name: 'Tutorial is locked' })

test('TC-BLD-21 A second editor sees who holds the lock', async ({
  newPerson,
  newTutorial,
  openAs,
}) => {
  const author = await newPerson('author')
  const made = await newTutorial(author.api)
  await Builder.open(await openAs(author.session), made.id)

  const page = await openAs((await newPerson('editor')).session)
  await page.goto(`/builder/${made.id}`)
  await expect(locked(page)).toBeVisible()
  await expect(page.getByText(`Currently being edited by ${author.person.fullName}`)).toBeVisible()
  await expect(page.getByText(/Since\s+\d{1,2}:\d{2}/)).toBeVisible()
  await expectAccessible(page, 'builder locked')
  // By its text: the bar has a button of the same name, with only an icon.
  await page.getByText('Back to Dashboard', { exact: true }).click()
  await expect(page).toHaveURL('/dashboard')
})

test('TC-BLD-21 An author sees that an editor holds the lock', async ({
  newPerson,
  newTutorial,
  openAs,
}) => {
  const author = await newPerson('author')
  const editor = await newPerson('editor')
  const made = await newTutorial(author.api)
  await Builder.open(await openAs(editor.session), made.id)

  const page = await openAs(author.session)
  await page.goto(`/builder/${made.id}`)
  await expect(locked(page)).toBeVisible()
  await expect(page.getByText(`Currently being edited by ${editor.person.fullName}`)).toBeVisible()
  await expect(page.getByText(/Since\s+\d{1,2}:\d{2}/)).toBeVisible()
  await expect(page).toHaveURL(`/builder/${made.id}`)
})

test('TC-BLD-23 Leaving the builder releases the lock', async ({
  newPerson,
  newTutorial,
  openAs,
}) => {
  const author = await newPerson('author')
  const editor = await newPerson('editor')
  const made = await newTutorial(author.api)
  const mine = await openAs(author.session)
  const theirs = await openAs(editor.session)

  /** The editor gets the lock, then gives it back. */
  const editorGetsIt = async () => {
    await expect(async () => {
      await theirs.goto(`/builder/${made.id}`)
      await expect(theirs.getByRole('button', { name: 'Save', exact: true })).toBeVisible()
      await expect(theirs.getByText('Opening builder…')).toHaveCount(0)
      await expect(locked(theirs)).toHaveCount(0, { timeout: 1_000 })
    }).toPass({ timeout: 15_000 })
    await theirs.goto('/dashboard')
    await expect(theirs.getByRole('heading', { name: 'Tutorials' })).toBeVisible()
  }

  const builder = await Builder.open(mine, made.id)
  await builder.bar.getByRole('button', { name: 'Back to Dashboard' }).click()
  await expect(mine).toHaveURL('/dashboard')
  await editorGetsIt()

  // WebKit asks a page about the test stack's own certificate, and one that is
  // closed can't answer. pages/builder/leave.spec.ts checks what Safari sends.
  if (inWebKit(mine.context())) return
  await Builder.open(mine, made.id)
  await mine.close({ runBeforeUnload: true })
  await editorGetsIt()
})

test('TC-ADM-12 See and force-release editing locks', async ({
  newPerson,
  newTutorial,
  openAs,
}) => {
  const author = await newPerson('author')
  const editor = await newPerson('editor')
  const made = await newTutorial(author.api)
  const mine = await openAs(author.session)
  await mine.clock.install()
  await Builder.open(mine, made.id)

  const admin = await openAs((await newPerson('admin')).session)
  await admin.goto('/admin/tutorials')
  await admin.getByRole('button', { name: /^Locks/ }).click()
  await expect(admin.getByRole('row').filter({ hasText: author.person.fullName })).toBeVisible()
  await expectAccessible(admin, 'admin locks')
  await admin.goto('/admin')
  const row = admin.getByRole('row').filter({ hasText: made.id })
  await expect(row).toContainText(author.person.fullName)
  await expectAccessible(admin, 'admin overview')
  await row.getByRole('button', { name: 'Force release' }).click()
  await expect(row).toHaveCount(0)

  // Nobody has taken the tutorial yet when the author's builder renews.
  const renewed = mine.waitForResponse(r => r.url().includes(`/tutorials/${made.id}/lock/`))
  await mine.clock.fastForward(FIVE_MINUTES)
  await renewed
  const second = await openAs(editor.session)
  await second.goto(`/builder/${made.id}`)
  test.fail(true, 'FLOW-20: the author’s builder silently takes the lock back')
  await expect(mine.getByText('Your editing session expired.')).toBeVisible()
  await expect(locked(second)).toHaveCount(0)
})

test('TC-NTF-06 The author hears that an admin released their lock', async ({
  admin,
  newPerson,
  newTutorial,
  openAs,
}) => {
  const author = await newPerson('author')
  const made = await newTutorial(author.api)
  await Builder.open(await openAs(author.session), made.id)
  await admin.delete(`/tutorials/admin/locks/${made.id}`)
  test.fail(true, 'FLOW-20: no notification is sent')
  await expect
    .poll(async () => JSON.stringify(await author.api.get('/notifications')))
    .toContain(made.title)
})
