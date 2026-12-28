// J-5: from an author's draft to a published tutorial, and out of readers'
// sight again. The cases are in docs/testing/cases/ (publishing, reading,
// notifications).
import { expectAccessible } from '../helpers/a11y.ts'
import type { Api } from '../helpers/api.ts'
import { Builder } from '../helpers/builder.ts'
import { unique } from '../helpers/env.ts'
import { expect, test, type Page } from '../helpers/test.ts'
import {
  dashboardRow,
  expectSearch,
  paragraph,
  savePage,
  type Tutorial,
} from '../helpers/tutorials.ts'

const statusOf = async (api: Api, id: string) =>
  (await api.get<Tutorial>(`/tutorials/${id}`)).status

/** Change the text of the page's first block, a paragraph, in the builder. */
async function rewrite(builder: Builder, text: string) {
  await builder.edit(builder.blocks.first())
  await builder.drawer.getByPlaceholder('Write your content here…').fill(text)
  await expect(builder.blocks.first()).toContainText(text)
}

async function openReview(page: Page, id: string, version: number) {
  await page.goto(`/review/${id}`)
  await expect(page.getByText(`Version ${version}, as submitted for review.`)).toBeVisible()
}

async function expectNotFound(page: Page, slug: string, ...secrets: string[]) {
  await page.goto(`/tutorial/${slug}`)
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(/isn’t available|not found/i)
  for (const secret of secrets) await expect(page.getByText(secret)).toHaveCount(0)
}

test('TC-READ-03 An unpublished tutorial is never shown', async ({ page }) => {
  for (const status of ['draft', 'in-review', 'approved', 'archived'])
    await expectNotFound(page, `seed-${status}-tutorial`, `Seed ${status} tutorial`)
  await expectNotFound(page, 'no-such-tutorial')
  await expect(page.getByRole('link', { name: /learn|tutorials/i }).first()).toBeVisible()
  await expectAccessible(page, 'tutorial not found')
})

/** Goes ahead where the page asks first. */
async function answer(page: Page, question: string, yes: string) {
  const dialog = page.getByRole('alertdialog')
  await expect(dialog.getByRole('heading', { name: question })).toBeVisible()
  await dialog.getByRole('button', { name: yes, exact: true }).click()
}

test('TC-PUB-01 An author submits a saved draft', async ({ newPerson, newTutorial, openAs }) => {
  const author = await newPerson('author')
  const made = await newTutorial(author.api)
  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  await rewrite(builder, 'Ready for review.')
  await builder.save()
  await builder.bar.getByRole('button', { name: 'Submit for Review' }).click()
  await expect(page.getByText('Submitted for review')).toBeVisible()
  await expect(builder.bar.getByText('in review', { exact: true })).toBeVisible()

  await page.goto('/dashboard')
  await expect(dashboardRow(page, made.title).getByText('in review', { exact: true })).toBeVisible()
  await expectAccessible(page, 'dashboard')

  const editor = await openAs((await newPerson('editor')).session)
  await openReview(editor, made.id, 2)
  await expect(editor.getByText('Ready for review.')).toBeVisible()
})

test('TC-PUB-03 Changes requested, then resubmitted', async ({
  newPerson,
  newTutorial,
  openAs,
}) => {
  const author = await newPerson('author')
  const made = await newTutorial(author.api, { status: 'in_review' })
  const editor = await openAs((await newPerson('editor')).session)
  await openReview(editor, made.id, 1)
  await editor.getByRole('button', { name: 'Request changes' }).click()
  await expect(editor.getByText('Sent back to the author as a draft.')).toBeVisible()

  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  await expect(builder.bar.getByText('draft', { exact: true })).toBeVisible()
  await rewrite(builder, 'Corrected as asked.')
  await builder.save()
  await builder.bar.getByRole('button', { name: 'Submit for Review' }).click()
  await expect(builder.bar.getByText('in review', { exact: true })).toBeVisible()

  await openReview(editor, made.id, 2)
  await expect(editor.getByText('Corrected as asked.')).toBeVisible()
})

test('TC-PUB-05 An editor reviews and approves', async ({ newPerson, newTutorial, openAs }) => {
  const author = await newPerson('author')
  const made = await newTutorial(author.api, { status: 'in_review' })
  const editor = await newPerson('editor')
  const page = await openAs(editor.session)
  await page.goto('/dashboard')
  await dashboardRow(page, made.title).getByRole('link', { name: 'Review' }).click()
  await expect(page.getByText('Version 1, as submitted for review.')).toBeVisible()
  await expect(page.getByText('First version.')).toBeVisible()
  await expect(page.getByRole('textbox')).toHaveCount(0)
  await expectAccessible(page, 'review')
  await page.getByRole('button', { name: 'Approve this version' }).click()
  await answer(page, 'Approve version 1?', 'Approve')
  await expect(page.getByText('Approved. An admin can now publish this version.')).toBeVisible()
  expect(await statusOf(editor.api, made.id)).toBe('approved')
})

test('TC-PUB-06 An action on a tutorial in the wrong status', async ({
  newPerson,
  newTutorial,
  openAs,
}) => {
  const author = await newPerson('author')
  const made = await newTutorial(author.api, { status: 'in_review' })
  const [one, two] = [await newPerson('editor'), await newPerson('editor')]
  const first = await openAs(one.session)
  const second = await openAs(two.session)
  await openReview(first, made.id, 1)
  await openReview(second, made.id, 1)
  await first.getByRole('button', { name: 'Request changes' }).click()
  await expect(first.getByText('Sent back to the author as a draft.')).toBeVisible()
  await second.getByRole('button', { name: 'Approve this version' }).click()
  await answer(second, 'Approve version 1?', 'Approve')
  await expect(second.getByText("Tutorial must be 'in_review' to perform 'approve'")).toBeVisible()
  expect(await statusOf(two.api, made.id)).toBe('draft')
})

test('TC-PUB-08 An admin publishes an approved tutorial', async ({
  page,
  newPerson,
  newTutorial,
  openAs,
}) => {
  const word = `zinc${unique()}`
  const author = await newPerson('author')
  const made = await newTutorial(author.api, {
    blocks: [paragraph('text', `The approved ${word} text.`)],
    status: 'approved',
  })
  const admin = await openAs((await newPerson('admin')).session)
  await admin.goto(`/review/${made.id}`)
  await admin.getByRole('button', { name: 'Publish this version' }).click()
  await answer(admin, 'Publish version 1?', 'Publish')
  await expect(admin.getByText('Published. Readers now see this version.')).toBeVisible()

  // Newest first, so it is on the first page.
  await page.goto('/learn')
  await page.getByRole('link', { name: made.title, exact: true }).click()
  await expect(page).toHaveURL(`/tutorial/${made.slug}`)
  await expect(page.getByText(`The approved ${word} text.`)).toBeVisible()
  await expectSearch(page, word, made.title, true)
  await expectAccessible(page, 'search')
})

test('TC-PUB-10 Unpublish', async ({ page, newPerson, newTutorial, openAs }) => {
  // Two words, as search keeps an answer for up to a minute (roadmap P1-25).
  const [word, second] = [`tin${unique()}`, `nickel${unique()}`]
  const author = await newPerson('author')
  const made = await newTutorial(author.api, {
    blocks: [paragraph('text', `About ${word} and ${second}.`)],
    status: 'published',
  })
  await expectSearch(page, word, made.title, true)

  const admin = await openAs((await newPerson('admin')).session)
  await admin.goto('/admin/tutorials')
  const row = admin.getByRole('row').filter({ hasText: made.title })
  await row.getByRole('button', { name: 'Unpublish' }).click()
  await expect(row.getByText('Draft', { exact: true })).toBeVisible()
  await expectAccessible(admin, 'admin tutorials')

  await expectNotFound(page, made.slug, word)
  await page.goto('/learn')
  await expect(page.getByRole('heading', { level: 1, name: 'Tutorials' })).toBeVisible()
  await expect(page.getByRole('link', { name: made.title, exact: true })).toHaveCount(0)
  await expectSearch(page, second, made.title, false)
})

test('TC-PUB-11 Archive from any status', async ({ page, newPerson, newTutorial, openAs }) => {
  test.slow()
  const author = await newPerson('author')
  const someone = await newPerson('admin')
  const admin = await openAs(someone.session)
  for (const status of ['draft', 'in_review', 'approved', 'published'] as const) {
    const made = await newTutorial(author.api, { status })
    await admin.goto('/admin/tutorials')
    const row = admin.getByRole('row').filter({ hasText: made.title })
    await row.getByRole('button', { name: 'Archive' }).click()
    await answer(admin, `Archive “${made.title}”?`, 'Archive')
    await expect(row.getByText('Archived', { exact: true })).toBeVisible()
    await expectNotFound(page, made.slug, 'First version.')
    for (const [who, action] of [
      [author.api, 'submit'],
      [someone.api, 'approve'],
      [someone.api, 'publish'],
    ] as const)
      await expect(who.post(`/tutorials/${made.id}/${action}`), action).rejects.toThrow(/ 409 /)
    expect(await statusOf(someone.api, made.id)).toBe('archived')
  }
})

test('TC-PUB-12 Saving during review doesn’t change what readers get', async ({
  page,
  newPerson,
  newTutorial,
  openAs,
}) => {
  const [reviewed, later] = [`iron${unique()}`, `gold${unique()}`]
  const author = await newPerson('author')
  const made = await newTutorial(author.api, {
    blocks: [paragraph('text', `The reviewed ${reviewed}.`)],
    status: 'in_review',
  })
  await savePage(author.api, made.id, [paragraph('text', `The later ${later}.`)])

  const editor = await openAs((await newPerson('editor')).session)
  await openReview(editor, made.id, 1)
  await editor.getByRole('button', { name: 'Approve this version' }).click()
  await answer(editor, 'Approve version 1?', 'Approve')
  await expect(editor.getByText('Approved. An admin can now publish this version.')).toBeVisible()
  const admin = await openAs((await newPerson('admin')).session)
  await admin.goto(`/review/${made.id}`)
  await admin.getByRole('button', { name: 'Publish this version' }).click()
  await answer(admin, 'Publish version 1?', 'Publish')
  await expect(admin.getByText('Published. Readers now see this version.')).toBeVisible()

  await page.goto(`/tutorial/${made.slug}`)
  await expect(page.getByText(`The reviewed ${reviewed}.`)).toBeVisible()
  await expect(page.getByText(later)).toHaveCount(0)
  await expectSearch(page, reviewed, made.title, true)
  await expectSearch(page, later, made.title, false)
})

test('TC-PUB-16 An author edits only their own tutorials', async ({
  admin,
  newPerson,
  newTutorial,
  openAs,
}) => {
  const theirs = await newTutorial(admin)
  const author = await newPerson('author')
  const own = await newTutorial(author.api)
  const page = await openAs(author.session)
  await page.goto('/dashboard')
  await expect(dashboardRow(page, own.title)).toBeVisible()
  await expect(page.getByTitle('Open in builder')).toHaveCount(1)

  // On a slow connection too: a message sent before what shows it was there got lost.
  await page.route(/\/assets\/toast-[^/]*\.js/, async route => {
    await new Promise(resolve => setTimeout(resolve, 1_000))
    await route.continue()
  })
  await page.goto(`/builder/${theirs.id}`)
  await expect(page.getByText('Could not open builder')).toBeVisible()
  await expect(page).toHaveURL('/dashboard')
  await expect(savePage(author.api, theirs.id, [])).rejects.toThrow(/ 403 /)
})

test('TC-PUB-17 Editors and admins edit any tutorial', async ({
  newPerson,
  newTutorial,
  openAs,
}) => {
  const author = await newPerson('author')
  const made = await newTutorial(author.api)
  for (const role of ['editor', 'admin'] as const) {
    const page = await openAs((await newPerson(role)).session)
    const builder = await Builder.open(page, made.id)
    await rewrite(builder, `Improved by an ${role}.`)
    await builder.save()
    await page.reload()
    await builder.ready()
    await expect(builder.blocks.first()).toContainText(`Improved by an ${role}.`)
    await page.goto('/dashboard') // gives the lock back for the next one
    await expect(page.getByRole('heading', { name: 'Tutorials' })).toBeVisible()
  }
})

// ── Notifications ─────────────────────────────────────────────────────────────
// No screen shows them yet (APD FLOW-1), so these cases go through the API and
// the notification socket, as docs/testing/cases/notifications.md says.

interface Notice {
  id: string
  message: string
  event: string
  tutorial_id: string
  read: boolean
}
const noticesOf = async (api: Api) => (await api.get<{ data: Notice[] }>('/notifications')).data
const about = (notices: Notice[], title: string) =>
  notices.filter(n => n.message.includes(title)).map(n => n.message)

/** Listen on the notification socket, in a browser of this person's. Returns
 *  what has arrived about the title so far. */
async function listen(page: Page, api: Api) {
  await page.goto('/privacy')
  const { ticket } = await api.post('/notifications/ws-ticket')
  await page.evaluate(async t => {
    const heard: string[] = ((window as any).heard = [])
    const ws = new WebSocket(`wss://${location.host}/ws/notifications?ticket=${t}`)
    ws.onmessage = e => heard.push(JSON.parse(e.data).message)
    await new Promise((resolve, reject) => {
      ws.onopen = resolve
      ws.onerror = reject
    })
  }, ticket)
  return (title: string) =>
    page.evaluate(t => (window as any).heard.filter((m: string) => m.includes(t)), title)
}

/** The last step of these cases: the person sees it under the bell. */
async function expectBell(page: Page) {
  await page.goto('/')
  await expect(page.getByRole('button', { name: 'Sign out' })).toBeVisible()
  test.fail(true, 'FLOW-1: no page shows the notifications')
  await expect(page.getByRole('button', { name: /notifications/i })).toBeVisible({ timeout: 3_000 })
}

test('TC-NTF-01 Editors and admins hear of a submission', async ({
  newPerson,
  newTutorial,
  openAs,
}) => {
  const author = await newPerson('author')
  const student = await newPerson('student')
  const editor = await newPerson('editor')
  const admin = await newPerson('admin')
  const made = await newTutorial(author.api)
  const said = [`"${made.title}" has been submitted for review.`]
  const heard = [await listen(await openAs(), editor.api), await listen(await openAs(), admin.api)]
  await author.api.post(`/tutorials/${made.id}/submit`)
  for (const told of heard) await expect.poll(() => told(made.title)).toEqual(said)
  for (const { api } of [editor, admin]) {
    await expect.poll(async () => about(await noticesOf(api), made.title)).toEqual(said)
    const [notice] = (await noticesOf(api)).filter(n => n.message === said[0])
    expect(notice).toMatchObject({ tutorial_id: made.id, event: 'submitted', read: false })
  }
  for (const { api } of [author, student])
    expect(about(await noticesOf(api), made.title)).toEqual([])
  await expectBell(await openAs(editor.session))
})

test('TC-NTF-02 Admins hear of an approval', async ({ newPerson, newTutorial, openAs }) => {
  const author = await newPerson('author')
  const editor = await newPerson('editor')
  const admin = await newPerson('admin')
  const made = await newTutorial(author.api, { status: 'in_review' })
  const heard = await listen(await openAs(), admin.api)
  const said = `"${made.title}" has been approved and is ready to publish.`
  await editor.api.post(`/tutorials/${made.id}/approve`)
  await expect.poll(() => heard(made.title)).toContain(said)
  await expect.poll(async () => about(await noticesOf(admin.api), made.title)).toContain(said)
  expect(about(await noticesOf(editor.api), made.title)).not.toContain(said)
  await expectBell(await openAs(admin.session))
})

for (const [id, name, status, action, message] of [
  ['TC-NTF-03', 'is published', 'approved', 'publish', 'has been published!'],
  ['TC-NTF-04', 'is unpublished', 'published', 'unpublish', 'has been unpublished.'],
] as const)
  test(`${id} The author hears that their tutorial ${name}`, async ({
    admin,
    newPerson,
    newTutorial,
    openAs,
  }) => {
    const author = await newPerson('author')
    const made = await newTutorial(author.api, { status })
    const heard = await listen(await openAs(), author.api)
    const said = `"${made.title}" ${message}`
    await admin.post(`/tutorials/${made.id}/${action}`)
    await expect.poll(() => heard(made.title)).toContain(said)
    await expect.poll(async () => about(await noticesOf(author.api), made.title)).toContain(said)
    await expectBell(await openAs(author.session))
  })

test('TC-NTF-05 The author hears that changes are requested', async ({
  newPerson,
  newTutorial,
  openAs,
}) => {
  const author = await newPerson('author')
  const made = await newTutorial(author.api, { status: 'in_review' })
  const editor = await openAs((await newPerson('editor')).session)
  await openReview(editor, made.id, 1)
  await editor.getByRole('button', { name: 'Request changes' }).click()
  test.fail(true, 'FLOW-7: no reason is asked for, and the author isn’t told')
  await expect(editor.getByRole('textbox', { name: /reason/i })).toBeVisible()
})

test('TC-NTF-09 Mark notifications as read', async ({ newPerson, newTutorial, openAs }) => {
  const author = await newPerson('author')
  const editor = await newPerson('editor')
  const made = [await newTutorial(author.api), await newTutorial(author.api)]
  for (const { id } of made) await author.api.post(`/tutorials/${id}/submit`)
  const mine = async () =>
    (await noticesOf(editor.api)).filter(n => made.some(t => t.id === n.tutorial_id))
  const unread = async () => (await mine()).filter(n => !n.read).length
  await expect.poll(unread).toBe(2)
  await editor.api.put(`/notifications/${(await mine())[0].id}/read`)
  expect(await unread()).toBe(1)
  await editor.api.put('/notifications/read-all')
  expect(await unread()).toBe(0)
  await expectBell(await openAs(editor.session))
})
