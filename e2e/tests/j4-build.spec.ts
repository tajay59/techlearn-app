// J-4: build a tutorial in the builder, block by block, and read it. The cases
// are in docs/testing/cases/ (builder, blocks, platform).
import { fileURLToPath } from 'node:url'
import { expectAccessible } from '../helpers/a11y.ts'
import type { Session } from '../helpers/accounts.ts'
import type { Api } from '../helpers/api.ts'
import { Builder } from '../helpers/builder.ts'
import { BASE_URL, unique } from '../helpers/env.ts'
import { expectClip } from '../helpers/media.ts'
import { expect, test as base, watchOf, type Page } from '../helpers/test.ts'
import {
  dashboardRow,
  expectSearch,
  paragraph,
  takeTo,
  type Block,
  type Tutorial,
} from '../helpers/tutorials.ts'
import type { Locator } from '@playwright/test'

const file = (name: string) =>
  fileURLToPath(new URL(`../../tests/seed/files/${name}`, import.meta.url))

/** One block: how the author sets it up, and what everyone then sees. */
interface Step {
  group: string
  name: string
  set: (b: Builder) => Promise<void>
  shows: (block: Locator, page: Page) => Promise<void>
  /** What a reader does with it, on the last block: it may leave the page. */
  reads?: (block: Locator, page: Page) => Promise<void>
}

const test = base.extend<{
  author: { session: Session; api: Api }
  /** Every step of docs/testing/cases/blocks.md: add the blocks, save, reload,
   *  publish, and read them signed out, on a computer and at 360 px. */
  roundTrip: (steps: Step[]) => Promise<void>
}>({
  author: async ({ newPerson }, use) => use(await newPerson('author')),
  roundTrip: async ({ author, admin, newTutorial, openAs }, use) => {
    await use(async steps => {
      test.slow()
      const made = await newTutorial(author.api, { blocks: [] })
      const page = await openAs(author.session)
      const builder = await Builder.open(page, made.id)
      for (const step of steps) {
        const block = await builder.add(step.group, step.name)
        await builder.edit(block)
        await step.set(builder)
        await builder.closeDrawer()
        await step.shows(block, page)
      }
      await builder.save()
      await page.reload()
      await builder.ready()
      await expect(builder.blocks).toHaveCount(steps.length)
      for (const [i, step] of steps.entries()) await step.shows(builder.blocks.nth(i), page)

      await takeTo(author.api, admin, made.id, 'published')
      for (const width of [1280, 360]) {
        const reader = await openAs(undefined, { viewport: { width, height: 800 } })
        const problems: string[] = []
        reader.on('console', m => {
          // No fault: an answer such as "in no series" (404), and WebKit's word
          // that it has no `allow-presentation`, which the video frames ask for.
          const harmless = /^Failed to load resource|is an invalid sandbox flag/
          if (
            m.type() === 'error' &&
            m.location().url.startsWith(BASE_URL) &&
            !harmless.test(m.text())
          )
            problems.push(m.text())
        })
        await reader.goto(`/tutorial/${made.slug}`)
        const blocks = reader.locator('[data-block-id]')
        await expect(blocks).toHaveCount(steps.length)
        for (const [i, step] of steps.entries()) {
          await blocks.nth(i).scrollIntoViewIfNeeded()
          await step.shows(blocks.nth(i), reader)
        }
        await steps.at(-1)!.reads?.(blocks.last(), reader)
        expect(problems, `errors in the console at ${width} px`).toEqual([])
      }
    })
  },
})

/** In the builder a code block opens as a text box, with a preview beside it. */
async function previewCode(where: Locator) {
  const preview = where.getByRole('button', { name: 'Preview', exact: true })
  if (await preview.isVisible()) await preview.click()
}

const loaded = (picture: Locator) =>
  expect
    .poll(() => picture.evaluate((i: HTMLImageElement) => i.complete && i.naturalWidth))
    .toBeGreaterThan(0)

// ── The builder ───────────────────────────────────────────────────────────────

test('TC-BLD-01 Create a tutorial from the Dashboard', async ({ author, openAs, deleteLater }) => {
  const title = `Dashboard Tutorial ${unique()}`
  const page = await openAs(author.session)
  await page.goto('/dashboard')
  await page.getByRole('button', { name: 'New Tutorial' }).click()
  await expectAccessible(page, 'dashboard: new tutorial')
  await page
    .getByPlaceholder(/e\.g\./)
    .first()
    .fill(title)
  await page.getByRole('combobox').selectOption('Seed networking')
  await page.getByRole('textbox').last().fill('What this one is about.')
  await page.getByRole('button', { name: 'Create & Open Builder' }).click()
  await expect(page).toHaveURL(/\/builder\/[0-9a-f]{24}$/)
  const id = page.url().split('/').pop()!
  deleteLater(id)
  const builder = new Builder(page)
  await builder.ready()
  await expect(builder.bar.getByText(title)).toBeVisible()
  await expect(builder.bar.getByText('draft', { exact: true })).toBeVisible()
  expect(await author.api.get(`/tutorials/${id}/lock`)).toMatchObject({ locked: true })
  expect(await author.api.get<Tutorial>(`/tutorials/${id}`)).toMatchObject({
    slug: title.toLowerCase().replaceAll(' ', '-'),
    category: 'Seed networking',
    description: 'What this one is about.',
  })
  await page.goto('/dashboard')
  await expect(dashboardRow(page, title).getByText('draft', { exact: true })).toBeVisible()
})

test('TC-BLD-02 Create a tutorial from the other “New tutorial” links', async ({
  author,
  newPerson,
  openAs,
  deleteLater,
}) => {
  test.slow()
  const authors = await openAs(author.session)
  const admins = await openAs((await newPerson('admin')).session)
  for (const [page, from] of [
    [authors, '/'],
    [authors, '/learn'],
    [admins, '/admin/tutorials'],
  ] as const) {
    await page.goto(from)
    await page.getByRole('link', { name: 'New tutorial' }).first().click()
    await expect(page).toHaveURL('/builder/new')
    const title = `From ${from} ${unique()}`
    await page.getByPlaceholder('e.g. Weather Station Calibration').fill(title)
    await page.getByPlaceholder('Brief description of the tutorial…').fill('Made for a test.')
    await page.getByRole('button', { name: 'Create & Open' }).click()
    await expect(page).toHaveURL(/\/builder\/[0-9a-f]{24}$/)
    deleteLater(page.url().split('/').pop()!)
    const builder = new Builder(page)
    await builder.ready()
    await expect(builder.bar.getByText(title)).toBeVisible()
    await builder.add('Content', 'Paragraph')
    await builder.save()
    await page.reload()
    await builder.ready()
    await expect(builder.blocks).toHaveCount(1)
    await expect(builder.blocks.first()).toContainText('Your paragraph text here…')
  }
})

test('TC-BLD-03 Set difficulty, tags and the web address', async ({
  page: reader,
  author,
  admin,
  newTutorial,
  openAs,
}) => {
  const made = await newTutorial(author.api)
  const slug = `own-address-${unique()}`
  const [tagOne, tagTwo] = [`first${unique()}`, `second${unique()}`]
  const title = `Renamed ${unique()}`
  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  await builder.bar.getByRole('button', { name: 'Details' }).click()
  const details = page.getByRole('dialog', { name: 'Tutorial details' })
  await expect(details.getByLabel('Title')).toHaveValue(made.title)
  await expectAccessible(page, 'builder: details')
  await details.getByLabel('Title').fill(title)
  await details.getByLabel('Web address').fill(slug)
  await details.getByRole('combobox', { name: 'Difficulty' }).press('Enter')
  await page.getByRole('option', { name: /advanced/i }).click()
  await details.getByRole('combobox', { name: 'Track' }).press('Enter')
  await page.getByRole('option', { name: 'Seed electronics' }).click()
  for (const tag of [tagOne, tagTwo]) {
    await details.getByRole('combobox', { name: 'Tags' }).fill(tag)
    await page.keyboard.press('Enter')
  }
  await details.getByLabel('Description').fill('A new description.')
  await details.getByRole('button', { name: 'Save details' }).click()
  await expect(page.getByText('Details saved')).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(builder.bar.getByText(title)).toBeVisible()

  await takeTo(author.api, admin, made.id, 'published')
  await reader.goto(`/tutorial/${slug}`)
  await expect(reader.getByRole('heading', { level: 1, name: title })).toBeVisible()
  for (const text of ['A new description.', 'advanced', `#${tagOne}`, `#${tagTwo}`])
    await expect(reader.getByText(text).first()).toBeVisible()
  await reader.goto('/learn')
  const card = reader.getByRole('link', { name: title, exact: true })
  await expect(card).toContainText('advanced')
  await expect(card).toContainText('Seed electronics')
  await expectSearch(reader, title, title, true)
  for (const query of [`tags=${tagOne}`, `tags=${tagTwo}&difficulty=advanced`]) {
    await reader.goto(`/search?${query}`)
    await expect(reader.getByRole('heading', { level: 2, name: title })).toBeVisible()
  }
  await reader.goto(`/search?tags=${tagOne}&difficulty=beginner`)
  await expect(reader.getByText('No results').first()).toBeVisible()
})

test('TC-BLD-05 Add blocks to the page', async ({ author, newTutorial, openAs }) => {
  const made = await newTutorial(author.api, { blocks: [] })
  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  await expect(page.getByText('Click a component from the left panel to add it')).toBeVisible()
  await expectAccessible(page, 'builder')
  await builder.add('Content', 'Paragraph')
  await builder.add('Content', 'Callout')
  await expect(builder.blocks.nth(0)).toContainText('Your paragraph text here…')
  await expect(builder.blocks.nth(1)).toContainText('Add your note here.')
  await builder.edit(builder.blocks.nth(1))
  await expect(builder.drawer.getByRole('heading', { name: 'Callout settings' })).toBeVisible()
  await expectAccessible(page, 'builder: settings')
})

test('TC-BLD-06 Resize and move blocks', async ({
  page: reader,
  author,
  admin,
  newTutorial,
  openAs,
}, info) => {
  const made = await newTutorial(author.api, {
    blocks: [paragraph('one', 'Block one.'), paragraph('two', 'Block two.')],
  })
  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  await builder.blocks.nth(1).dragTo(builder.blocks.nth(0))
  await expect(builder.blocks).toContainText(['Block two.', 'Block one.'])

  // Dragged down, a block lands under the one it is dropped on: so is the line
  const [upper, lower] = [builder.blocks.nth(0), builder.blocks.nth(1)]
  await upper.hover()
  await page.mouse.down()
  await lower.hover()
  await lower.hover()
  await expect(lower).toHaveCSS('border-bottom-width', '2px')
  await expect(lower).toHaveCSS('border-top-width', '0px')
  await info.attach('drop line', { body: await page.screenshot(), contentType: 'image/png' })
  await page.mouse.up()
  await expect(builder.blocks).toContainText(['Block one.', 'Block two.'])
  await builder.blocks.nth(1).dragTo(builder.blocks.nth(0))
  await expect(builder.blocks).toContainText(['Block two.', 'Block one.'])
  await builder.save()
  await builder.mode('preview')
  await expect(page.locator('[data-block-id]')).toContainText(['Block two.', 'Block one.'])
  await takeTo(author.api, admin, made.id, 'published')
  await reader.goto(`/tutorial/${made.slug}`)
  await expect(reader.locator('[data-block-id]')).toContainText(['Block two.', 'Block one.'])

  await builder.mode('edit')
  await builder.edit(builder.blocks.first())
  test.fail(true, 'TPF-8: the builder has no control for a block’s width')
  await expect(builder.drawer.getByText(/columns|block width/i)).toBeVisible({ timeout: 3_000 })
})

test('TC-BLD-07 Remove and hide blocks', async ({
  page: reader,
  author,
  admin,
  newTutorial,
  openAs,
}) => {
  const made = await newTutorial(author.api, {
    blocks: [
      paragraph('kept', 'Block to keep.'),
      paragraph('hidden', 'Block to hide.'),
      paragraph('gone', 'Block to delete.'),
    ],
  })
  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  await builder.edit(builder.blocks.nth(2))
  await builder.drawer.getByTitle('Delete block').click()
  await expect(builder.blocks).toContainText(['Block to keep.', 'Block to hide.'])
  await builder.edit(builder.blocks.nth(1))
  await builder.drawer.getByTitle('Toggle visibility').click()
  await expect(builder.blocks.nth(1).locator('.gs-block')).toHaveCSS('opacity', '0.5')
  await builder.save()
  await page.reload()
  await builder.ready()
  await expect(builder.blocks).toHaveCount(2)
  await takeTo(author.api, admin, made.id, 'published')
  await reader.goto(`/tutorial/${made.slug}`)
  await expect(reader.locator('[data-block-id]')).toHaveCount(1)
  await expect(reader.getByText('Block to hide.')).toHaveCount(0)

  await builder.mode('preview')
  await expect(page.getByText('Block to keep.')).toBeVisible()
  await expect(page.getByText('Block to hide.')).toHaveCount(0)
})

test('TC-BLD-13 Save makes a new version', async ({ author, newTutorial, openAs }) => {
  const made = await newTutorial(author.api)
  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  await builder.edit(builder.blocks.first())
  await builder.fill('Write your content here…', 'Second version.')
  // Hold the answer back a moment, so that "Saving…" can be seen.
  await page.route('**/page-tree', async route => {
    if (route.request().method() === 'PUT') await expect(page.getByText('Saving…')).toBeVisible()
    await route.continue()
  })
  await builder.save()
  await page.unrouteAll({ behavior: 'wait' })
  await builder.bar.getByRole('button', { name: 'Version history' }).click()
  const newest = page.getByText(/^v?(ersion )?2\b/i).first()
  await expect(newest).toBeVisible()
  await expectAccessible(page, 'builder: versions')
  const { data: versions } = await author.api.get<{ data: { version_number: number }[] }>(
    `/tutorials/${made.id}/versions`,
  )
  expect(versions.map(v => v.version_number)).toEqual([2, 1])
  await page.reload()
  await builder.ready()
  await expect(builder.blocks.first()).toContainText('Second version.')
})

test('TC-BLD-25 Preview on a computer and a phone', async ({
  author,
  newTutorial,
  openAs,
}, info) => {
  const made = await newTutorial(author.api)
  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  const canvas = page.locator('.tutorial-canvas')
  await expect(builder.palette).toBeInViewport()
  for (const [mode, width] of [
    ['preview', null],
    ['mobile', 375],
  ] as const) {
    await builder.mode(mode)
    await expect(page.getByTitle('Edit block')).toHaveCount(0)
    await expect(builder.palette).not.toBeInViewport()
    await expect(page.getByText('First version.')).toBeVisible()
    if (width) await expect.poll(async () => (await canvas.boundingBox())!.width).toBe(width)
    await expectAccessible(page, `builder: ${mode}`)
    await info.attach(mode, { body: await page.screenshot(), contentType: 'image/png' })
  }
  await builder.mode('edit')
  await expect(page.getByTitle('Edit block')).toHaveCount(1)
  await expect(builder.bar.getByText('Saved', { exact: true })).toBeVisible()
  await expect(builder.bar.getByTitle('Undo (Ctrl+Z)')).toBeDisabled()

  // The top bar fits the window, with its last button in sight: beside each
  // other on a small laptop, on more lines in a narrower window.
  for (const width of [1280, 1366, 1536, 768, 390, 320]) {
    await page.setViewportSize({ width, height: 800 })
    await expect
      .poll(() => builder.bar.evaluate(bar => bar.scrollWidth - innerWidth), `bar at ${width} px`)
      .toBeLessThanOrEqual(0)
    await expect(builder.bar.getByRole('button', { name: 'Submit for Review' })).toBeInViewport({
      ratio: 1,
    })
    expect((await builder.bar.getByTitle(made.title).boundingBox())!.width).toBeGreaterThan(100)
    if (width < 1200) {
      // The list of components shuts, and leaves nothing lying over the page
      await expect(builder.palette).not.toBeInViewport()
      await expect(page.locator('.v-navigation-drawer__scrim')).toHaveCount(0, { timeout: 2_000 })
      await builder.edit(builder.blocks.first())
      await builder.closeDrawer()
      await expect(page.locator('.v-navigation-drawer__scrim')).toHaveCount(0, { timeout: 2_000 })
    }
    await info.attach(`bar ${width}`, {
      body: await page.screenshot(),
      contentType: 'image/png',
    })
  }
})

// ── The blocks ────────────────────────────────────────────────────────────────

const text =
  (...parts: (string | RegExp)[]) =>
  async (block: Locator) => {
    for (const part of parts) await expect(block).toContainText(part)
  }

test('TC-BLK-01 Text and layout blocks', async ({ roundTrip }) => {
  await roundTrip([
    {
      group: 'Content',
      name: 'Hero',
      set: async b => {
        await b.drawer.getByLabel('Title text').fill('Light an LED')
        await b.section('Subtitle')
        await b.drawer.getByLabel('Subtitle text').fill('With one resistor')
        await b.drawer.getByRole('tab', { name: 'Container' }).click()
        await b.drawer
          .getByRole('group', { name: 'Background', exact: true })
          .getByRole('button', { name: 'image', exact: true })
          .click()
        await b.upload(
          b.drawer.getByRole('button', { name: 'Choose from library' }).first(),
          file('resistor.png'),
        )
      },
      shows: async block => {
        await text('Light an LED', 'With one resistor')(block)
        await expect(block.locator('[style*="/media/"]').first()).toBeVisible()
      },
    },
    {
      group: 'Content',
      name: 'Section Heading',
      set: async b => {
        await b.drawer.getByRole('button', { name: 'H3', exact: true }).click()
        await b.drawer.getByLabel('Section title text').fill('The parts')
      },
      shows: async block => {
        await expect(block.getByRole('heading', { level: 3 })).toContainText('The parts')
      },
    },
    {
      group: 'Content',
      name: 'Heading',
      set: async b => {
        await b.drawer.getByRole('button', { name: 'H4', exact: true }).click()
        await b.drawer.getByLabel('Heading text').fill('The circuit')
      },
      shows: async block => {
        await expect(block.getByRole('heading', { level: 4, name: 'The circuit' })).toBeVisible()
      },
    },
    {
      group: 'Content',
      name: 'Paragraph',
      set: b =>
        b.fill(
          'Write your content here…',
          'The **long leg** goes first.\n\nSee [the parts](/learn) for more.',
        ),
      shows: async block => {
        await expect(block.locator('strong, b')).toHaveText('long leg')
        await expect(block.getByRole('link', { name: 'the parts' })).toHaveAttribute(
          'href',
          '/learn',
        )
      },
    },
    ...['Note', 'Warning', 'Tip', 'Important'].map(kind => ({
      group: 'Content',
      name: 'Callout',
      set: async (b: Builder) => {
        await b.drawer.getByRole('button', { name: kind, exact: true }).click()
        await b.fill('Callout body text…', `A callout of the kind ${kind}.`)
      },
      shows: text(`A callout of the kind ${kind}.`),
    })),
    {
      group: 'Content',
      name: 'Note',
      set: b => b.fill('Note body text…', 'Mind the polarity.'),
      shows: text('Mind the polarity.'),
    },
    {
      group: 'Content',
      name: 'Table',
      set: async b => {
        for (let n = 0; n < 3; n++)
          await b.drawer.getByRole('button', { name: 'Add', exact: true }).click()
        for (let n = 0; n < 4; n++)
          await b.drawer.getByRole('button', { name: 'Add row', exact: true }).click()
        const cells = b.drawer.getByPlaceholder('—', { exact: true })
        await expect(cells).toHaveCount(12)
        for (let n = 0; n < 12; n++) await cells.nth(n).fill(`cell ${n + 1}`)
      },
      shows: async block => {
        await expect(block.getByRole('columnheader')).toHaveCount(3)
        await expect(block.getByRole('row')).toHaveCount(5)
        await expect(block.getByRole('cell', { name: 'cell 12', exact: true })).toBeVisible()
      },
    },
    {
      group: 'Interactive',
      name: 'Button',
      set: async b => {
        await b.fill('Click here', 'Read the next one')
        await b.fill('https://', '/tutorial/seed-published-tutorial')
      },
      shows: async block => {
        await expect(block.getByRole('link', { name: 'Read the next one' })).toHaveAttribute(
          'href',
          '/tutorial/seed-published-tutorial',
        )
      },
      reads: async (block, page) => {
        await block.getByRole('link', { name: 'Read the next one' }).click()
        await expect(
          page.getByRole('heading', { level: 1, name: 'Seed published tutorial' }),
        ).toBeVisible()
      },
    },
  ])
})

test('TC-BLK-02 Media and file blocks', async ({ roundTrip }) => {
  const video = 'https://www.youtube.com/embed/aqz-KE-bpKQ'
  await roundTrip([
    {
      group: 'Content',
      name: 'Image',
      set: async b => {
        await b.upload(
          b.drawer.getByRole('button', { name: 'Choose from library…' }),
          file('resistor.png'),
        )
        await b.fill('Describe the image', 'A resistor')
        await b.fill('Image caption (optional)', 'The seed’s resistor')
      },
      shows: async block => {
        await loaded(block.getByRole('img', { name: 'A resistor' }))
        await expect(block).toContainText('The seed’s resistor')
      },
    },
    {
      group: 'Content',
      name: 'Video',
      set: async b => {
        await b.drawer.getByRole('button', { name: 'Asset Library' }).click()
        await b.upload(
          b.drawer.getByRole('button', { name: 'Choose from library…' }),
          file('clip.mp4'),
        )
      },
      shows: block => expectClip(block.locator('video')),
    },
    {
      group: 'Content',
      name: 'Video',
      set: b => b.fill(/youtube\.com\/embed/, video),
      shows: async block => {
        await expect(block.locator('iframe')).toHaveAttribute('src', /youtube(-nocookie)?\.com/)
      },
    },
    {
      group: 'Content',
      name: 'PDF Viewer',
      set: b => b.upload(b.drawer.getByRole('button', { name: 'Browse' }), file('datasheet.pdf')),
      shows: async block => {
        await expect(block.locator('canvas').first()).toBeVisible({ timeout: 20_000 })
      },
    },
    {
      group: 'Content',
      name: 'Download',
      set: async b => {
        await b.upload(b.drawer.getByRole('button', { name: 'Browse' }), file('datasheet.pdf'))
        await b.fill('Download', 'Get the datasheet')
      },
      shows: text('Get the datasheet'),
    },
  ])
})

test('TC-BLK-03 Carousel', async ({ roundTrip }) => {
  await roundTrip([
    {
      group: 'Content',
      name: 'Carousel',
      set: async b => {
        for (let n = 1; n <= 3; n++) {
          await b.drawer.getByRole('button', { name: 'Add slide' }).click()
          await b.drawer.locator('.v-expansion-panel-title').last().click()
          await b.upload(
            b.drawer
              .getByRole('button', { name: /choose|library|browse/i })
              .filter({ visible: true })
              .last(),
            file(n === 2 ? 'large-photo.jpg' : 'resistor.png'),
          )
          await b.fill('Describe the image', `Picture ${n}`)
          await b.fill('Slide caption (optional)', `Slide ${n}`)
        }
      },
      shows: async block => {
        await loaded(block.locator('img[alt="Picture 1"]'))
        await expect(block).toContainText('Slide 1')
      },
    },
  ])
})

test('TC-BLK-04 Code, maths, diagrams, serial monitor and HTML embed', async ({ roundTrip }) => {
  await roundTrip([
    {
      group: 'Technical',
      name: 'Code Block',
      set: async b => {
        await b.fill('e.g. main.ts', 'blink.py')
        await b.closeDrawer()
        await b.blocks.first().getByPlaceholder('Paste or type your code here…').fill('print("on")')
      },
      shows: async block => {
        await previewCode(block)
        await expect(block).toContainText('print("on")')
        await expect(block.locator('span[style*="color"]').first()).toBeVisible()
      },
    },
    {
      group: 'Technical',
      name: 'Equation',
      set: b => b.fill(/^e\.g\. \\frac/, '\\frac{\\sqrt{x}}{2}'),
      shows: async block => {
        await expect(block.locator('.katex .sqrt').first()).toBeVisible()
      },
    },
    {
      group: 'Technical',
      name: 'Mermaid',
      set: b => b.fill(/flowchart TD/, 'flowchart LR\n  Sensor --> Broker'),
      shows: async block => {
        await expect(block.locator('svg').filter({ hasText: 'Broker' }).first()).toBeVisible({
          timeout: 20_000,
        })
        await expect(block).not.toContainText('-->')
      },
    },
    {
      group: 'Technical',
      name: 'Serial Monitor',
      set: async () => {},
      shows: text('9600'),
    },
    {
      group: 'Technical',
      name: 'HTML Embed',
      set: async b => {
        await b.fill('<div>Your HTML here</div>', '<p id="out">Nothing yet</p>')
        await b.fill(/my-class/, '#out { color: rgb(0, 0, 200); }')
        await b.fill('// Runs on mount', "document.getElementById('out').textContent = 'It ran'")
      },
      shows: async block => {
        const out = block.frameLocator('iframe').frameLocator('iframe').locator('#out')
        await expect(out).toHaveText('It ran')
        await expect(out).toHaveCSS('color', 'rgb(0, 0, 200)')
      },
    },
  ])
})

test('TC-BLK-05 Annotated code', async ({ roundTrip }) => {
  await roundTrip([
    {
      group: 'Technical',
      name: 'Annotated Code',
      set: async b => {
        await b.fill('Paste your code here…', 'led = 13\nprint(led)')
        for (const [line, note] of [
          ['1', 'The pin'],
          ['2', 'Show it'],
        ]) {
          await b.sectionButton(/^Annotations/, 'Add').click()
          await b.field('Start line').fill(line)
          await b.fill('Short title', note)
        }
      },
      shows: text('led = 13', 'print(led)', 'The pin', 'Show it'),
      // On a phone the notes are under the code; beside it they left no room.
      reads: async block => {
        const code = await block.locator('.annotated-code-block').boundingBox()
        expect(code!.width).toBeGreaterThan(250)
      },
    },
  ])
})

test('TC-BLK-06 Quiz, poll, tabs, accordion, timeline and procedure', async ({ roundTrip }) => {
  await roundTrip([
    {
      group: 'Interactive',
      name: 'Quiz',
      set: async b => {
        await b.fill('Knowledge check', 'Two questions')
        for (const n of [1, 2]) {
          await b.drawer.getByRole('button', { name: 'Add Question' }).click()
          await b.fill('Question text…', `Question ${n}?`)
          await b.fill('Option 1…', `Right ${n}`)
          await b.fill('Option 2…', `Wrong ${n}`)
          await b.drawer.getByTitle('Mark as correct').nth(-2).click()
        }
      },
      shows: text('Two questions', 'Question 1?', 'Right 1', 'Wrong 1'),
    },
    {
      group: 'Interactive',
      name: 'Poll',
      set: async b => {
        await b.fill('What do you think?', 'Which board?')
        for (const option of ['Uno', 'Nano', 'Pico']) {
          await b.fill('New option…', option)
          await b.drawer.getByRole('button', { name: 'Add', exact: true }).click()
        }
      },
      shows: text('Which board?', 'Uno', 'Nano', 'Pico'),
    },
    {
      group: 'Interactive',
      name: 'Tabs',
      set: async b => {
        await b.fill('New tab…', 'Third tab')
        await b.drawer.getByRole('button', { name: 'Add', exact: true }).click()
        await b.closeDrawer()
        const block = b.blocks.nth(2)
        for (const name of ['Tab 1', 'Tab 2', 'Third tab']) {
          await block.getByRole('tab', { name }).click()
          // While one tab slides out and the next one in, both have the button in sight.
          const add = block.getByRole('button', { name: 'Add block' }).filter({ visible: true })
          await expect(add).toHaveCount(1)
          await add.click()
          const choices = b.page
            .getByText('Choose block type')
            .locator('..')
            .getByRole('button', { name: 'Paragraph' })
            .filter({ visible: true })
          await choices.click()
          await expect(choices).toHaveCount(0)
        }
      },
      shows: async (block, page) => {
        const third = block.getByRole('tab', { name: 'Third tab' })
        await block.getByRole('tab', { name: 'Tab 1' }).click()
        await third.focus()
        await page.keyboard.press('Enter')
        await expect(third).toHaveAttribute('aria-selected', 'true')
        await expect(
          block.getByText('Your paragraph text here…').filter({ visible: true }),
        ).toHaveCount(1)
      },
    },
    {
      group: 'Interactive',
      name: 'Accordion',
      set: async b => {
        for (const n of [1, 2, 3]) {
          await b.fill('New item title…', `Section ${n}`)
          await b.drawer.getByRole('button', { name: 'Add', exact: true }).click()
        }
      },
      shows: async (block, page) => {
        const second = block.getByRole('button', { name: 'Section 2' })
        await expect(block.getByRole('button', { name: /^Section \d/ })).toHaveCount(3)
        // The builder may show it open to start with.
        const open = (await second.getAttribute('aria-expanded')) === 'true'
        await second.click()
        await expect(second).toHaveAttribute('aria-expanded', String(!open))
        await second.focus()
        await page.keyboard.press('Enter')
        await expect(second).toHaveAttribute('aria-expanded', String(open))
      },
    },
    {
      group: 'Interactive',
      name: 'Timeline',
      set: async b => {
        for (const year of ['1962', '1977', '1991', '2005']) {
          await b.drawer.getByRole('button', { name: 'Add event' }).click()
          await b.drawer.locator('.v-expansion-panel .v-expansion-panel-title').nth(-2).click()
          await b.fill('Event title', `Event of ${year}`)
          await b.fill('e.g. Jan 2024', year)
        }
      },
      shows: text('Event of 1962', '1977', 'Event of 1991', '2005'),
    },
    {
      group: 'Interactive',
      name: 'Step-by-Step',
      set: async b => {
        await b.fill('e.g. Soldering the headers', 'Five steps')
        for (const n of [1, 2, 3, 4, 5]) {
          await b.drawer.getByRole('button', { name: 'Add step' }).click()
          await b.fill('Step title…', `Step number ${n}`)
        }
      },
      shows: text('Five steps', 'Step number 1', 'Step number 5'),
    },
  ])
})

test('TC-BLK-07 Flashcard deck, image hotspot and comparison table', async ({ roundTrip }) => {
  await roundTrip([
    {
      group: 'Interactive',
      name: 'Flashcard Deck',
      set: async b => {
        await b.fill('Flashcards', 'Units')
        for (const [front, back] of [
          ['Volt', 'Potential'],
          ['Ampere', 'Current'],
          ['Ohm', 'Resistance'],
        ]) {
          await b.drawer.getByRole('button', { name: 'Add card' }).click()
          await b.fill('What is...?', front)
          await b.fill('The answer is...', back)
        }
      },
      shows: text('Units', 'Volt'),
    },
    {
      group: 'Interactive',
      name: 'Image Hotspot',
      set: async b => {
        await b.upload(
          b.drawer.getByRole('button', { name: 'Choose from library…' }),
          file('resistor.png'),
        )
        await b.fill('Describe the image', 'The bands')
        for (const pin of ['First band', 'Second band']) {
          await b.drawer.getByRole('button', { name: 'Add pin' }).click()
          await b.fill('Pin label', pin)
        }
      },
      shows: async block => {
        await loaded(block.getByRole('img', { name: 'The bands' }))
        for (const pin of ['First band', 'Second band'])
          await expect(
            block
              .getByText(pin)
              .or(block.getByRole('button', { name: pin }))
              .first(),
          ).toBeAttached()
      },
    },
    {
      group: 'Interactive',
      name: 'Comparison Table',
      set: async b => {
        await b.fill('e.g. Microcontroller Comparison', 'Two boards')
        for (const n of [1, 2]) {
          await b.sectionButton(/^Columns/, 'Add').click()
          await b.drawer.getByRole('button', { name: 'Column settings' }).last().click()
          await b.fill('e.g. ATmega328P', `Board ${n}`)
        }
        for (const n of [1, 2, 3]) {
          await b.sectionButton(/^Rows/, 'Add').click()
          await b.drawer.getByRole('button', { name: 'Row settings' }).last().click()
          await b.fill('e.g. Clock Speed', `Measure ${n}`)
          await b.fill('Value (markdown supported)', `value ${n}`)
        }
      },
      shows: text('Two boards', 'Board 1', 'Board 2', 'Measure 1', 'Measure 3', 'value 3'),
    },
  ])
})

const SIMULATIONS = [
  ['sim_electronics', 'https://www.falstad.com/circuit/circuitjs.html'],
  ['sim_physics', 'https://phet.colorado.edu/sims/html/ohms-law/latest/'],
  ['sim_embedded', 'https://wokwi.com/projects/new/arduino-uno'],
  ['sim_signal', 'https://www.falstad.com/fourier/'],
  ['sim_weather', 'https://www.geogebra.org/calculator'],
  ['sim_control', 'https://circuitverse.org/simulator'],
]
const simulation = (id: string, src: string, type = 'sim_physics'): Block => ({
  id,
  type,
  props: { src, title: id },
})

test('TC-BLK-09 Simulation blocks', async ({
  page: reader,
  author,
  admin,
  newTutorial,
  openAs,
}) => {
  const made = await newTutorial(author.api, {
    blocks: SIMULATIONS.map(([type, src]) => simulation(type, src, type)),
  })
  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  await expect(builder.blocks).toHaveCount(6)
  await builder.edit(builder.blocks.first())
  await builder.fill('https://sim.example.com/embed/…', 'https://simulator.example.com/')
  await expect(builder.drawer.getByRole('alert')).toContainText(
    "simulator.example.com isn't on the list of simulation sites.",
  )
  await builder.closeDrawer()
  const refused = page.waitForResponse(r => r.request().method() === 'PUT')
  await builder.bar.getByRole('button', { name: 'Save', exact: true }).click()
  expect((await refused).status()).toBe(422)
  await expect(page.getByText('Not saved')).toBeVisible()

  await takeTo(author.api, admin, made.id, 'published')
  await reader.goto(`/tutorial/${made.slug}`)
  for (const [i, [, src]] of SIMULATIONS.entries()) {
    const block = reader.locator('[data-block-id]').nth(i)
    await block.scrollIntoViewIfNeeded()
    await expect(block.locator('iframe')).toHaveAttribute('src', src)
  }
  for (const [, src] of SIMULATIONS) await expect.poll(() => watchOf(reader).outside).toContain(src)

  test.fail(true, 'TPF-12: the palette has no simulation blocks, so an author can’t add one')
  await expect(builder.palette.getByText(/simulation|electronics/i).first()).toBeVisible({
    timeout: 3_000,
  })
})

test('TC-BLK-10 A tutorial saved by an older version still opens', async ({
  page: reader,
  admin,
  author,
  newTutorial,
  openAs,
}) => {
  test.slow()
  const SHOWN: Record<string, (string | RegExp)[]> = {
    '1.0': [/P\s*=\s*V\s*I/, 'Old', "print('old page')"],
    '1.1': ['An old quiz', 'Is this page old?', 'Yes'],
    '1.2': ['An old title', 'Styled the old way'],
    '1.3': ['An old poll?', 'Yes', 'No'],
    '1.4': ['Old tab one', 'Old tab two'],
    '1.5': ['An old question'],
    '1.6': ['An old event', '2020', 'Written before the timeline changed'],
    '1.7': ['An old button'],
  }
  const { data: all } = await admin.get<{ data: Tutorial[] }>(
    '/tutorials?status=published&per_page=100',
  )
  const missing: string[] = []
  const page = await openAs(author.session)
  for (const [version, texts] of Object.entries(SHOWN)) {
    const seeded = all.find(t => t.title === `Seed page of version ${version}`)!
    const { layout } = await admin.get(`/tutorials/${seeded.id}/page-tree`)
    // A copy, so that saving it leaves the seed's as it is.
    const copy = await newTutorial(author.api, { blocks: [] })
    await author.api.post(`/tutorials/${copy.id}/lock/acquire`)
    await author.api.put(`/tutorials/${copy.id}/page-tree`, {
      schema_version: version,
      layout,
      _save_type: 'manual',
    })
    await author.api.delete(`/tutorials/${copy.id}/lock/release`)
    const builder = await Builder.open(page, copy.id)
    const inBuilder = async () => {
      const canvas = page.locator('.tutorial-canvas')
      await expect(canvas).toContainText(`Saved at schema version ${version}.`)
      await previewCode(canvas)
      for (const part of texts) await expect(canvas).toContainText(part)
    }
    await inBuilder()
    await builder.save()
    expect((await author.api.get(`/tutorials/${copy.id}/page-tree`)).schema_version).toBe('1.8')
    await page.reload()
    await builder.ready()
    await inBuilder()

    await reader.goto(`/tutorial/${seeded.slug}`)
    await expect(reader.getByText(`Saved at schema version ${version}.`)).toBeVisible()
    for (const part of texts)
      await expect(reader.locator('[data-block-id]').filter({ hasText: part }).first())
        .toBeVisible({ timeout: 3_000 })
        .catch(() => missing.push(`${version}: ${part}`))
  }
  test.fail(true, 'TPF-7: readers get an older page as it was saved, without the renamed settings')
  expect(missing).toEqual([])
})
