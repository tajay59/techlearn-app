// J-6: correct a published tutorial without a new review. The cases are in
// docs/testing/cases/publishing.md.
import { expectAccessible } from '../helpers/a11y.ts'
import { Builder } from '../helpers/builder.ts'
import { unique } from '../helpers/env.ts'
import { expect, test } from '../helpers/test.ts'
import { expectSearch, paragraph } from '../helpers/tutorials.ts'

const TEXT = 'Write your content here…'

test('TC-PUB-14 An editor pushes a fix live', async ({ page, newPerson, newTutorial, openAs }) => {
  const [before, after] = [`leed${unique()}`, `lead${unique()}`]
  const author = await newPerson('author')
  const made = await newTutorial(author.api, {
    blocks: [paragraph('text', `The ${before} wire.`)],
    status: 'published',
  })
  await page.goto(`/tutorial/${made.slug}`)
  await expect(page.getByText(`The ${before} wire.`)).toBeVisible()

  const editor = await newPerson('editor')
  const builder = await Builder.open(await openAs(editor.session), made.id)
  await builder.edit(builder.blocks.first())
  await builder.drawer.getByPlaceholder(TEXT).fill(`The ${after} wire.`)
  await builder.save()
  await expectAccessible(builder.page, 'builder')
  // Saved, but not yet what readers get.
  await page.reload()
  await expect(page.getByText(`The ${before} wire.`)).toBeVisible()

  await builder.bar.getByRole('button', { name: 'Push to live' }).click()
  await expect(builder.page.getByText('Changes pushed to live site')).toBeVisible()
  await expect(builder.bar.getByText('published', { exact: true })).toBeVisible()
  expect((await editor.api.get(`/tutorials/${made.id}`)).status).toBe('published')

  await page.reload()
  await expect(page.getByText(`The ${after} wire.`)).toBeVisible()
  await expectSearch(page, after, made.title, true)
  await expectSearch(page, before, made.title, false)
})

test('TC-PUB-15 Authors can’t push live', async ({ page, newPerson, newTutorial, openAs }) => {
  const author = await newPerson('author')
  const made = await newTutorial(author.api, {
    blocks: [paragraph('text', 'The reviewed words.')],
    status: 'published',
  })
  const builder = await Builder.open(await openAs(author.session), made.id)
  await builder.edit(builder.blocks.first())
  await builder.drawer.getByPlaceholder(TEXT).fill('Words nobody reviewed.')
  await builder.save()
  // The button is there for authors today (APD FLOW-11); the server refuses.
  const answered = builder.page.waitForResponse(r => r.url().endsWith('/push-live'))
  await builder.bar.getByRole('button', { name: 'Push to live' }).click()
  expect((await answered).status()).toBe(403)
  await expect(builder.page.getByText('Push to live failed')).toBeVisible()

  await page.goto(`/tutorial/${made.slug}`)
  await expect(page.getByText('The reviewed words.')).toBeVisible()
  await expect(page.getByText('Words nobody reviewed.')).toHaveCount(0)
})
