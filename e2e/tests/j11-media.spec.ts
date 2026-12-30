// J-11: pictures, videos, PDFs and the asset library. The cases are in
// docs/testing/cases/ (media, notifications).
import { readFile } from 'node:fs/promises'
import { expectAccessible } from '../helpers/a11y.ts'
import type { Session } from '../helpers/accounts.ts'
import { AssetLibrary } from '../helpers/admin.ts'
import type { Api } from '../helpers/api.ts'
import { Builder } from '../helpers/builder.ts'
import { unique } from '../helpers/env.ts'
import { freshFile, seedFile, uprightPhoto } from '../helpers/files.ts'
import { expectClip } from '../helpers/media.ts'
import { about, expectBell, listen, noticesOf } from '../helpers/notices.ts'
import { expect, test as base, type Page } from '../helpers/test.ts'
import { paragraph, savePage, takeTo } from '../helpers/tutorials.ts'
import type { Locator } from '@playwright/test'

/** A video is converted by one worker, in turn. */
const CONVERTED = { timeout: 90_000 }

const test = base.extend<{
  author: { session: Session; api: Api }
  /** Admin › Asset library, with the files whose names have this in them. */
  library: (name?: string) => Promise<AssetLibrary>
}>({
  author: async ({ newPerson }, use) => use(await newPerson('author')),
  library: async ({ newPerson, openAs }, use) => {
    await use(async name =>
      AssetLibrary.open(await openAs((await newPerson('admin')).session), name),
    )
  },
})

const picture = (id: string, asset: string) => ({
  id,
  type: 'image',
  props: { asset_id: asset, alt: `Picture ${id}` },
})

const state = async (api: Api, id: string): Promise<string> =>
  (await api.get<{ transcode_status: string }>(`/assets/${id}`)).transcode_status

/** Wait until an <img> has its picture. */
const loaded = async (image: Locator) => {
  await image.scrollIntoViewIfNeeded()
  await expect
    .poll(() => image.evaluate((i: HTMLImageElement) => i.naturalWidth))
    .toBeGreaterThan(0)
}

const status = async (page: Page, asset: string) =>
  (await page.request.get(`/media/${asset}`, { headers: { 'Cache-Control': 'no-cache' } })).status()

test('TC-MED-01 An uploaded image is optimised for the web', async ({
  page: reader,
  admin,
  author,
  library,
  newTutorial,
  openAs,
}) => {
  const photo = await uprightPhoto()
  const drawing = await freshFile('resistor.png')
  const made = await newTutorial(author.api, { blocks: [] })
  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  await builder.edit(await builder.add('Content', 'Image'))
  const files = await builder.openLibrary(
    builder.drawer.getByRole('button', { name: 'Choose from library…' }),
  )
  for (const file of [drawing, photo]) {
    await files.locator('input[type="file"]').setInputFiles(file)
    await expect(files.getByTitle(file.name).first()).toBeVisible({ timeout: 30_000 })
    await loaded(files.getByRole('img', { name: file.name }).first())
  }
  await expect(files.getByText('Optimized')).toBeVisible()
  await expectAccessible(page, 'asset picker')
  await files.getByRole('button', { name: 'Select', exact: true }).click()
  await builder.fill('Describe the image', 'A photo')
  await builder.closeDrawer()
  await loaded(builder.blocks.getByRole('img', { name: 'A photo' }))
  await builder.save()
  await builder.mode('preview')
  await loaded(page.getByRole('img', { name: 'A photo' }))

  const assets = await library(photo.name)
  await expect(assets.file(photo.name).getByText('OPTIMISED')).toBeVisible()
  await assets.view(photo.name)
  await expect(assets.details.getByText(/^\s*\d+×\d+\s*$/)).toBeVisible()
  await expectAccessible(assets.page, 'admin assets: details')

  await takeTo(author.api, admin, made.id, 'published')
  const sent = reader.waitForResponse(
    r => new URL(r.url()).pathname.startsWith('/media/') && r.request().resourceType() === 'image',
  )
  await reader.goto(`/tutorial/${made.slug}`)
  const shown = reader.getByRole('img', { name: 'A photo' })
  await loaded(shown)
  const answer = await sent
  expect(answer.headers()['content-type']).toBe('image/webp')
  expect((await answer.body()).length).toBeLessThan(photo.buffer.length)
  // Lying down it is 6000 × 4000. Upright, and at most 1920 high:
  const size = await shown.evaluate((i: HTMLImageElement) => [i.naturalWidth, i.naturalHeight])
  expect(size).toEqual([1280, 1920])
})

test('TC-MED-02 A file of a type that isn’t allowed', async ({ author, newTutorial, openAs }) => {
  const made = await newTutorial(author.api, { blocks: [] })
  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  const files = await builder.openLibrary()
  const svg = '<svg xmlns="http://www.w3.org/2000/svg" width="9" height="9"/>'
  for (const [name, mimeType, content] of [
    ['drawing.svg', 'image/svg+xml', `<?xml version="1.0"?>${svg}`],
    ['parts.zip', 'application/zip', 'PK\x05\x06' + '\0'.repeat(18)],
    ['notes.png', 'image/png', 'Only words, whatever the name says.'],
  ]) {
    const answered = page.waitForResponse(
      r => r.url().endsWith('/api/v1/assets') && r.request().method() === 'POST',
    )
    const buffer = Buffer.from(content, 'latin1')
    await files.locator('input[type="file"]').setInputFiles({ name, mimeType, buffer })
    expect((await answered).status(), name).toBe(415)
    await expect(files.getByText('Unsupported file type')).toBeVisible()
    await expect(files.getByTitle(name)).toHaveCount(0)
  }
  expect((await author.api.get('/assets')).data).toEqual([])
})

test('TC-MED-03 A video is converted in the background', async ({
  page: reader,
  admin,
  author,
  library,
  newTutorial,
  openAs,
}) => {
  test.slow()
  const clip = await freshFile('clip.mp4')
  const made = await newTutorial(author.api, { blocks: [] })
  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  const files = await builder.openLibrary()
  await files.locator('input[type="file"]').setInputFiles(clip)
  await expect(files.getByText('Processing…')).toBeVisible()
  await files.getByRole('button', { name: 'Close', exact: true }).click()
  await expect(files).toHaveCount(0)

  // The builder stays usable meanwhile.
  await builder.edit(await builder.add('Content', 'Paragraph'))
  await builder.fill('Write your content here…', 'Watch this.')
  const [{ id }] = (await author.api.get<{ data: { id: string }[] }>('/assets')).data
  const ready = 'Your video has finished processing and is ready to use.'
  await expect.poll(() => state(author.api, id), CONVERTED).toBe('ready')
  await expect.poll(async () => about(await noticesOf(author.api), ready)).toHaveLength(1)

  const assets = await library(clip.name)
  await assets.view(clip.name)
  await expect(assets.details.getByText('Ready', { exact: true })).toBeVisible()

  await builder.edit(await builder.add('Content', 'Video'))
  await builder.drawer.getByRole('button', { name: 'Asset Library' }).click()
  const again = await builder.openLibrary(
    builder.drawer.getByRole('button', { name: 'Choose from library…' }),
  )
  await again.getByTitle(clip.name).first().click()
  await again.getByRole('button', { name: 'Select', exact: true }).click()
  await builder.save()
  await takeTo(author.api, admin, made.id, 'published')

  await reader.goto(`/tutorial/${made.slug}`)
  const video = reader.locator('video')
  await video.scrollIntoViewIfNeeded()
  await expectClip(video, { plays: true })
})

test('TC-MED-04 A video that fails, and its retry @main', async ({ author, library }) => {
  test.slow()
  const damaged = await freshFile('damaged.mp4')
  const id = await author.api.upload(damaged)
  await expect.poll(() => state(author.api, id), CONVERTED).toBe('failed')
  const failed = 'Video processing failed. Please try uploading again.'
  await expect.poll(async () => about(await noticesOf(author.api), failed)).toHaveLength(1)

  const assets = await library(damaged.name)
  await expect(assets.file(damaged.name).getByText('FAILED')).toBeVisible()
  await expectAccessible(assets.page, 'admin assets')
  await assets.press(damaged.name, 'Retry transcode')
  await expect(assets.page.getByText('Transcode re-queued')).toBeVisible()
  // It is tried again, and says so again.
  await expect
    .poll(async () => about(await noticesOf(author.api), failed).length, CONVERTED)
    .toBe(2)
  expect(await state(author.api, id)).toBe('failed')
  await assets.search(damaged.name.slice(0, -1))
  await expect(assets.file(damaged.name).getByText('FAILED')).toBeVisible()
})

test('TC-MED-07 An admin changes the largest video size @main', async ({
  admin,
  author,
  newPerson,
  openAs,
}) => {
  const old = await admin.get<{ video_max_upload_mb?: number }>('/settings')
  try {
    const page = await openAs((await newPerson('admin')).session)
    await page.goto('/admin/settings')
    const limit = page.getByLabel('Video Upload Limit (MB)')
    await limit.fill('1')
    await page.getByRole('button', { name: 'Save changes' }).click()
    await expect(page.getByText(/saved/i).first()).toBeVisible()
    await expectAccessible(page, 'admin settings')
    await page.reload()
    await expect(limit).toHaveValue('1')
    await author.api.upload(await freshFile('clip.mp4', { atLeast: 500 * 1024 }))
    const large = await freshFile('clip.mp4', { atLeast: 2 * 1024 * 1024 })
    test.fail(true, 'MED-3: the setting is saved but not applied')
    await expect(author.api.upload(large)).rejects.toThrow('File exceeds 1MB limit')
  } finally {
    await admin.put('/settings', { video_max_upload_mb: old.video_max_upload_mb ?? 500 })
  }
})

test('TC-MED-08 Embed a YouTube or Vimeo video', async ({
  page: reader,
  admin,
  author,
  newTutorial,
  openAs,
}) => {
  const made = await newTutorial(author.api, { blocks: [] })
  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  const videos: [string, RegExp][] = [
    ['https://www.youtube.com/watch?v=aqz-KE-bpKQ', /youtube-nocookie\.com\/embed\/aqz-KE-bpKQ/],
    ['https://youtu.be/aqz-KE-bpKQ', /youtube-nocookie\.com\/embed\/aqz-KE-bpKQ/],
    ['https://vimeo.com/1084537', /player\.vimeo\.com\/video\/1084537/],
  ]
  for (const [i, [address, player]] of videos.entries()) {
    await builder.edit(await builder.add('Content', 'Video'))
    await builder.fill(/youtube\.com\/embed/, address)
    await expect(builder.drawer.getByRole('alert')).toHaveCount(0)
    await builder.save()
    await builder.mode('preview')
    await expect(page.locator('iframe').nth(i)).toHaveAttribute('src', player)
    await builder.mode('edit')
  }
  await takeTo(author.api, admin, made.id, 'published')
  await reader.goto(`/tutorial/${made.slug}`)
  for (const [i, [, player]] of videos.entries())
    await expect(reader.locator('iframe').nth(i)).toHaveAttribute('src', player)

  await builder.edit(await builder.add('Content', 'Video'))
  await builder.fill(/youtube\.com\/embed/, 'https://example.com/video/1')
  await expect(builder.drawer.getByText(/Only YouTube and Vimeo videos/)).toBeVisible()
  await expect(builder.blocks.last().locator('iframe')).toHaveCount(0)
})

test('TC-MED-09 Show a PDF in the page', async ({ admin, author, newTutorial, openAs }) => {
  const made = await newTutorial(author.api, { blocks: [] })
  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  for (const mayDownload of [true, false]) {
    await builder.edit(await builder.add('Content', 'PDF Viewer'))
    await builder.upload(
      builder.drawer.getByRole('button', { name: 'Browse' }),
      seedFile('datasheet.pdf'),
    )
    if (!mayDownload) await builder.drawer.getByLabel('Allow download').click()
  }
  await builder.save()
  await takeTo(author.api, admin, made.id, 'published')
  for (const width of [1280, 390]) {
    const reader = await openAs(undefined, { viewport: { width, height: 800 } })
    await reader.goto(`/tutorial/${made.slug}`)
    const pdfs = reader.locator('[data-block-id]')
    for (const [i, buttons] of [1, 0].entries()) {
      const pdf = pdfs.nth(i)
      await pdf.scrollIntoViewIfNeeded()
      await expect(pdf.locator('canvas').first()).toBeVisible({ timeout: 20_000 })
      await expect(pdf.getByText('1 / 1')).toBeVisible()
      await expect(pdf.getByTitle('Download PDF')).toHaveCount(buttons)
      expect((await pdf.boundingBox())!.width).toBeLessThanOrEqual(width)
    }
  }
})

test('TC-MED-10 Offer a file to download', async ({
  browserName,
  page: reader,
  admin,
  author,
  newTutorial,
  openAs,
}) => {
  const made = await newTutorial(author.api, { blocks: [] })
  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  await builder.edit(await builder.add('Content', 'Download'))
  await builder.upload(
    builder.drawer.getByRole('button', { name: 'Browse' }),
    seedFile('datasheet.pdf'),
  )
  await builder.fill('Download', 'Get the datasheet')
  await builder.save()
  await takeTo(author.api, admin, made.id, 'published')
  await reader.goto(`/tutorial/${made.slug}`)
  await expect(reader.getByText('Get the datasheet')).toBeVisible()
  const link = reader.getByRole('link', { name: 'Download' })
  const sent = await readFile(seedFile('datasheet.pdf'))
  if (browserName === 'webkit') {
    // Playwright's WebKit starts no download from an address whose certificate
    // it was told to ignore, as the test stack's is (seen on Windows; over HTTP
    // it does). So there the test looks at the link and fetches the file itself.
    await expect(link).toHaveAttribute('download')
    const got = await reader.request.get((await link.getAttribute('href'))!)
    expect(await got.body()).toEqual(sent)
    const name = got.headers()['content-disposition'] ?? (await link.getAttribute('download'))
    expect(name).toMatch(/datasheet/)
    return
  }
  const started = reader.waitForEvent('download')
  await link.click()
  const file = await started
  expect(await readFile(await file.path())).toEqual(sent)
  expect(file.suggestedFilename()).toMatch(/datasheet.*\.pdf$/)
})

test('TC-MED-11 Tag, search and sort files', async ({ admin, library }) => {
  // A set of files of this test's own, from the smallest to the largest.
  const set = unique()
  const word = `middle${set}`
  const [small, middle, large] = await Promise.all([
    freshFile('resistor.png', { called: `${set} small` }),
    freshFile('resistor.png', { called: `${set} ${word}`, atLeast: 9_000 }),
    freshFile('resistor.png', { called: `${set} large`, atLeast: 20_000 }),
  ])
  for (const file of [middle, large, small]) await admin.upload(file)
  const assets = await library(set)
  const { page } = assets
  const sort = page.getByRole('combobox').filter({ hasText: 'Newest first' })
  for (const [order, files] of [
    ['Newest first', [small, large, middle]],
    ['Oldest first', [middle, large, small]],
    ['Largest first', [large, middle, small]],
  ] as const) {
    await sort.selectOption(order)
    await expect.poll(() => assets.names()).toEqual(files.map(f => f.name))
  }

  // The tag of the case, `wiring`, with the set's name: the stack has other files.
  const tag = `wiring-${set}`
  for (const { name } of [small, large]) {
    await assets.view(name)
    await assets.details.getByRole('button', { name: 'Add tag' }).click()
    await assets.details.getByPlaceholder('tag name…').fill(tag)
    await assets.details.getByPlaceholder('tag name…').press('Enter')
    await expect(assets.details.getByTitle(`Remove tag '${tag}'`)).toBeVisible()
    await assets.details.getByTitle('Close (Esc)').click()
  }
  await assets.reload()
  await page.getByRole('button', { name: tag, exact: true }).click()
  await expect
    .poll(async () => (await assets.names()).sort(), { timeout: 30_000 })
    .toEqual([large.name, small.name])

  await assets.search(word)
  await expect.poll(() => assets.names()).toEqual([]) // it hasn't the tag
  await assets.reload()
  await assets.search(word)
  await expect.poll(() => assets.names()).toEqual([middle.name])

  // The list of all files, answered late, doesn't take the place of a search.
  let answer = () => {}
  const late = new Promise<void>(go => (answer = go))
  const all = (url: URL) => url.pathname === '/api/v1/assets' && !url.searchParams.get('q')
  await page.route(all, async route => {
    await late
    await route.continue()
  })
  await assets.reload()
  await assets.search(word)
  await expect.poll(() => assets.names()).toEqual([middle.name])
  const answered = page.waitForResponse(r => all(new URL(r.url())))
  answer()
  await (await answered).finished()
  await page.evaluate(() => new Promise(drawn => setTimeout(drawn, 250)))
  expect(await assets.names()).toEqual([middle.name])
})

test('TC-MED-12 See where a file is used', async ({ author, library, newTutorial }) => {
  const used = await freshFile('resistor.png')
  const unused = await freshFile('resistor.png')
  const asset = await author.api.upload(used)
  await author.api.upload(unused)
  const made = [
    await newTutorial(author.api, { name: 'Uses a picture', blocks: [picture('one', asset)] }),
    await newTutorial(author.api, { name: 'Uses it too', blocks: [picture('two', asset)] }),
  ]
  // What the asset picker says to the server when a file is chosen.
  for (const [i, { id }] of made.entries())
    await author.api.post(`/assets/${asset}/ref`, {
      tutorial_id: id,
      block_id: ['one', 'two'][i],
      field: 'asset_id',
    })

  const assets = await library(unused.name)
  await assets.view(unused.name)
  await expect(assets.details.getByText('Not used')).toBeVisible()
  await assets.details.getByTitle('Close (Esc)').click()
  await assets.search(used.name)
  await assets.view(used.name)
  await assets.details.getByRole('button', { name: '2 tutorials' }).click()
  for (const { title } of made)
    await expect(assets.details.getByRole('link', { name: title })).toBeVisible()

  const address = await assets.details
    .getByRole('link', { name: made[0].title })
    .getAttribute('href')
  await assets.page.goto(address!)
  await expect(new Builder(assets.page).bar.getByText(made[0].title)).toBeVisible()
})

test('TC-MED-13 Move to trash and restore', async ({ page: visitor, admin, library }) => {
  const file = await freshFile('resistor.png')
  const asset = await admin.upload(file)
  expect(await status(visitor, asset)).toBe(200)
  const assets = await library(file.name)
  const { page } = assets
  await assets.press(file.name, 'Delete')
  await expect(page.getByRole('heading', { name: 'Move to trash?' })).toBeVisible()
  await expectAccessible(page, 'admin assets: move to trash')
  await page.getByRole('button', { name: 'Move to trash' }).click()
  await expect(page.getByText('Asset moved to trash')).toBeVisible()
  await expect(assets.file(file.name)).toHaveCount(0)
  await expect.poll(() => status(visitor, asset)).toBe(404)

  await assets.openTrash()
  await expectAccessible(page, 'admin assets: trash')
  await assets.inTrash(file.name).getByRole('button', { name: 'Restore' }).click()
  await expect(page.getByText('Asset restored')).toBeVisible()
  await expect(assets.inTrash(file.name)).toHaveCount(0)
  await expect.poll(() => status(visitor, asset)).toBe(200)
  await AssetLibrary.open(page, file.name)
  await expect(assets.file(file.name)).toBeVisible()
})

test('TC-MED-14 A file in use needs confirmation', async ({
  page: visitor,
  author,
  library,
  newTutorial,
  openAs,
}) => {
  // 1. An admin, and a picture in a published tutorial.
  const used = await freshFile('resistor.png')
  const asset = await author.api.upload(used)
  const shown = await newTutorial(author.api, {
    name: 'Shows a picture',
    blocks: [picture('one', asset)],
    status: 'published',
  })
  const assets = await library(used.name)
  const { page } = assets
  await assets.press(used.name, 'Delete')
  await page.getByRole('button', { name: 'Move to trash' }).click()
  await expect(page.getByRole('heading', { name: 'Asset is in use' })).toBeVisible()
  await expect(page.getByRole('listitem').filter({ hasText: shown.title })).toBeVisible()
  await expectAccessible(page, 'admin assets: in use')
  expect(await status(visitor, asset)).toBe(200)
  await page.getByRole('button', { name: 'Delete anyway' }).click()
  await expect(page.getByText('Asset moved to trash')).toBeVisible()
  await expect.poll(() => status(visitor, asset)).toBe(404)

  // 2. An author, with one file in a saved draft and one that nothing uses.
  const inDraft = await freshFile('resistor.png')
  const spare = await freshFile('resistor.png')
  const draft = await newTutorial(author.api, { name: 'A draft' })
  await savePage(author.api, draft.id, [
    paragraph('text', 'With a picture.'),
    picture('pic', await author.api.upload(inDraft)),
  ])
  await author.api.upload(spare)
  const mine = await openAs(author.session)
  const files = await (await Builder.open(mine, draft.id)).openLibrary()
  const remove = async (name: string) => {
    const card = files
      .getByTitle(name)
      .locator('xpath=ancestor::*[.//button[@title="Delete asset"]][1]')
    await card.hover()
    await card.getByTitle('Delete asset').click()
    await files
      .getByText(/Move to trash\?/)
      .locator('xpath=following::button[normalize-space()="Delete"][1]')
      .click()
  }
  await remove(inDraft.name)
  await expect(files.getByText("This file is in use, so it can't be deleted:")).toBeVisible()
  await expect(files.getByText(draft.title)).toBeVisible()
  await expect(files.getByRole('button', { name: 'Delete anyway' })).toHaveCount(0)
  await expect(files.getByTitle(inDraft.name)).toBeVisible()
  await files
    .getByText(draft.title)
    .locator('xpath=following::button[normalize-space()="Cancel"][1]')
    .click()
  await remove(spare.name)
  await expect(files.getByTitle(spare.name)).toHaveCount(0)
  await expect(files.getByTitle(inDraft.name)).toBeVisible()
})

test('TC-MED-15 Delete for good', async ({ page: visitor, admin, library }) => {
  const file = await freshFile('resistor.png')
  const asset = await admin.upload(file)
  await admin.delete(`/assets/${asset}`)
  const assets = await library()
  const { page } = assets
  await assets.openTrash()
  await assets.inTrash(file.name).getByTitle('Permanently delete').click()
  await expect(page.getByRole('heading', { name: 'Permanently delete?' })).toBeVisible()
  await page.getByRole('button', { name: 'Delete forever' }).click()
  await expect(page.getByText('Asset permanently deleted')).toBeVisible()
  await expect(assets.inTrash(file.name)).toHaveCount(0)
  expect(await status(visitor, asset)).toBe(404)
  await expect(admin.post(`/assets/${asset}/restore`)).rejects.toThrow('404')
})

for (const [id, name, source, message] of [
  ['TC-NTF-07', 'is ready', 'clip.mp4', 'Your video has finished processing and is ready to use.'],
  ['TC-NTF-08', 'failed', 'damaged.mp4', 'Video processing failed. Please try uploading again.'],
] as const)
  test(`${id} The uploader hears that a video ${name} @main`, async ({
    author,
    newPerson,
    openAs,
  }) => {
    test.slow()
    const others = [await newPerson('author'), await newPerson('admin')]
    const heard = await listen(await openAs(), author.api)
    await author.api.upload(await freshFile(source))
    await expect.poll(() => heard(message), CONVERTED).toEqual([message])
    await expect.poll(async () => about(await noticesOf(author.api), message)).toEqual([message])
    for (const { api } of others) expect(about(await noticesOf(api), message)).toEqual([])
    await expectBell(await openAs(author.session))
  })
