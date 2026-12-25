// J-10: how a tutorial looks: a block's own style over the site's theme, a
// tutorial's own fonts, and what the builder says about hard-to-read text. The
// cases are in docs/testing/cases/builder.md.
import { fileURLToPath } from 'node:url'
import { expectAccessible } from '../helpers/a11y.ts'
import { setBrandColour } from '../helpers/admin.ts'
import { Builder } from '../helpers/builder.ts'
import { expectLook, looks } from '../helpers/looks.ts'
import { expect, test } from '../helpers/test.ts'
import { paragraph, takeTo } from '../helpers/tutorials.ts'

const PICTURE = fileURLToPath(new URL('../../tests/seed/files/resistor.png', import.meta.url))

test('TC-BLD-09 Style a block', async ({ page: reader, newPerson, newTutorial, openAs, admin }) => {
  const author = await newPerson('author')
  const callout = (id: string, body: string) => ({
    id,
    type: 'callout',
    props: { variant: 'note', header: '', body },
  })
  const heading = (id: string, text: string) => ({
    id,
    type: 'heading',
    props: { text, level: 'h2' },
  })
  const made = await newTutorial(author.api, {
    blocks: [
      callout('styled', 'The styled callout.'),
      heading('coloured', 'The styled heading'),
      callout('plain', 'The plain callout.'),
      heading('dull', 'The plain heading'),
    ],
  })
  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  const { drawer } = builder

  await builder.edit(builder.blocks.nth(0))
  await builder.tab('Container')
  await drawer.getByPlaceholder('#ffffff').fill('#fff3cd')
  // "Width" is also the caption of the block's own width, above the border's.
  await drawer.getByText('Border', { exact: true }).scrollIntoViewIfNeeded()
  const border = drawer.getByText('Border', { exact: true })
  await border.locator('xpath=following::input[1]').fill('3px')
  await drawer.getByPlaceholder('#000000').fill('#7a4f01')
  await builder.field('Border radius').fill('14px')
  await builder.field('Padding').fill('26px')
  await expectAccessible(page, 'builder: box settings')

  await builder.edit(builder.blocks.nth(1))
  await builder.field('Color').fill('#7a1fa2')
  await drawer.getByRole('combobox', { name: 'Font family' }).fill('Lora')
  await page.getByRole('option', { name: 'Lora', exact: true }).click()
  await builder.closeDrawer()

  // The colour fills the callout; the rest is a box around it.
  const filled = { 'background-color': 'rgb(255, 243, 205)' }
  const boxed = {
    'border-top-width': '3px',
    'border-top-color': 'rgb(122, 79, 1)',
    'border-top-style': 'solid',
    'border-top-left-radius': '14px',
    'padding-top': '26px',
  }
  /** The styles show here, and on nothing else. */
  const check = async (where: typeof page) => {
    await expectLook(where.getByText('The styled callout.'), filled)
    await expectLook(where.getByText('The styled callout.'), boxed)
    const title = where.getByRole('heading', { name: 'The styled heading' })
    await expect(title).toHaveCSS('color', 'rgb(122, 31, 162)')
    await expect(title).toHaveCSS('font-family', /^"?Lora/)
    const plain = where.getByText('The plain callout.')
    await expect(plain).toBeVisible()
    for (const look of [filled, boxed])
      expect(await looks(plain, Object.keys(look))).not.toContainEqual(look)
    const dull = where.getByRole('heading', { name: 'The plain heading' })
    await expect(dull).not.toHaveCSS('color', 'rgb(122, 31, 162)')
    await expect(dull).not.toHaveCSS('font-family', /^"?Lora/)
  }
  await check(page)
  await builder.save()
  await builder.mode('preview')
  await check(page)
  await takeTo(author.api, admin, made.id, 'published')
  await reader.goto(`/tutorial/${made.slug}`)
  await check(reader)
})

test('TC-BLD-10 The site theme is the default', async ({
  admin,
  newPerson,
  newTutorial,
  openAs,
}) => {
  const author = await newPerson('author')
  const numbered = (number: string, props = {}) => ({
    id: `n${number}`,
    type: 'section_heading',
    props: { number, text: `Part ${number}`, level: 'h2', ...props },
  })
  const made = await newTutorial(author.api, {
    blocks: [
      numbered('07'),
      numbered('08', { numberConfig: { typography: { color: '#b00020' } } }),
    ],
  })
  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  const number = (n: string) => page.getByText(n, { exact: true })
  const own = 'rgb(176, 0, 32)'
  const themed = 'rgb(11, 79, 58)'
  await expect(number('07')).toBeVisible()
  await expect(number('07')).not.toHaveCSS('color', themed)
  await expect(number('08')).toHaveCSS('color', own)

  const { theme } = await admin.get<{ theme: Record<string, unknown> }>('/settings')
  try {
    // Dark enough on white for the accessibility checks of tests beside this one.
    const settings = await openAs((await newPerson('admin')).session)
    await setBrandColour(settings, '#0B4F3A')
    await expectAccessible(settings, 'admin theme')
    await page.reload()
    await builder.ready()
    await expect(number('07')).toHaveCSS('color', themed)
    await expect(number('08')).toHaveCSS('color', own)

    await builder.edit(builder.blocks.nth(1))
    const section = builder.drawer.getByRole('button', { name: 'Number', exact: true })
    if ((await section.getAttribute('aria-expanded')) !== 'true') await section.click()
    const colour = builder.field('Color')
    await expect(colour).toHaveValue('#b00020')
    await colour.fill('')
    await expect(number('08')).toHaveCSS('color', themed)
    await builder.save()
    await page.reload()
    await builder.ready()
    await expect(number('08')).toHaveCSS('color', themed)
  } finally {
    await admin.put('/settings', { theme })
  }
})

test('TC-BLD-11 Give one tutorial its own fonts', async ({
  page: reader,
  admin,
  newPerson,
  newTutorial,
  openAs,
}) => {
  const author = await newPerson('author')
  const blocks = [
    { id: 'title', type: 'heading', props: { text: 'A heading in it', level: 'h2' } },
    paragraph('text', 'Some words in it.'),
  ]
  const made = await newTutorial(author.api, { blocks })
  const other = await newTutorial(author.api, { blocks, status: 'published' })
  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  await builder.bar.getByRole('button', { name: /Font Pairing Explorer|^H · / }).click()
  const explorer = page.getByRole('dialog').filter({ hasText: 'Font Pairing Explorer' })
  await explorer.getByRole('combobox').last().fill('Lora')
  await page.getByRole('option', { name: 'Lora', exact: true }).click()
  const pairing = explorer
    .getByText('Raleway', { exact: true })
    .locator('xpath=ancestor::div[.//button[normalize-space()="Apply to tutorial"]][1]')
  await expectAccessible(page, 'builder: fonts')
  await pairing.getByRole('button', { name: 'Apply to tutorial' }).click()
  await expect(page.getByText('Fonts applied')).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(explorer).toBeHidden()

  const check = async (where: typeof page, heading: RegExp, body: RegExp) => {
    const title = where.getByRole('heading', { name: 'A heading in it' })
    await expect(title).toHaveCSS('font-family', heading)
    await expect(where.getByRole('paragraph').filter({ hasText: 'Some words in it.' })).toHaveCSS(
      'font-family',
      body,
    )
  }
  const chosen = [/^"?Lora/, /^"?Raleway/] as const
  const site = [/^(?!"?(Lora|Raleway))/, /^(?!"?(Lora|Raleway))/] as const
  await check(page, ...chosen)
  await builder.mode('preview')
  await check(page, ...chosen)
  await takeTo(author.api, admin, made.id, 'published')
  await reader.goto(`/tutorial/${made.slug}`)
  await check(reader, ...chosen)
  await reader.goto(`/tutorial/${other.slug}`)
  await check(reader, ...site)
})

test('TC-BLD-26 Poor text contrast is flagged', async ({ newPerson, newTutorial, openAs }) => {
  const author = await newPerson('author')
  const made = await newTutorial(author.api, {
    blocks: [
      { id: 'title', type: 'heading', props: { text: 'Hard to read', level: 'h2' } },
      { id: 'note', type: 'callout', props: { variant: 'note', header: '', body: 'Also pale.' } },
    ],
  })
  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  const { drawer } = builder
  await builder.edit(builder.blocks.nth(0))
  await builder.field('Color').fill('#cccccc')
  await drawer.getByRole('button', { name: 'Accessibility', exact: true }).click()
  await expect(drawer.getByText('1.61:1')).toBeVisible()
  await expect(drawer.getByText('fail', { exact: true })).toBeVisible()
  await expectAccessible(page, 'builder: contrast')
  await builder.field('Color').fill('#333333')
  await expect(drawer.getByText('12.63:1')).toBeVisible()
  await expect(drawer.getByText('fail', { exact: true })).toHaveCount(0)

  await builder.edit(builder.blocks.nth(1))
  test.fail(true, 'DES-10: a callout’s settings have neither a text colour nor the contrast check')
  await expect(drawer.getByText('Contrast', { exact: true })).toBeVisible({ timeout: 3_000 })
})

test('TC-BLD-27 Missing alt text and skipped heading levels are flagged', async ({
  newPerson,
  newTutorial,
  openAs,
}) => {
  const author = await newPerson('author')
  const made = await newTutorial(author.api, {
    blocks: [{ id: 'two', type: 'heading', props: { text: 'Level two', level: 'h2' } }],
  })
  const page = await openAs(author.session)
  const builder = await Builder.open(page, made.id)
  await builder.edit(await builder.add('Content', 'Image'))
  await builder.upload(builder.drawer.getByRole('button', { name: /^Choose from/ }), PICTURE)
  await builder.edit(await builder.add('Content', 'Heading'))
  await builder.drawer.getByRole('button', { name: 'H4', exact: true }).click()
  await expect(builder.blocks.nth(2).getByRole('heading', { level: 4 })).toBeVisible()
  test.fail(true, 'BLD-11: the builder checks neither alt text nor the order of headings')
  await expect(page.getByText(/(no|missing|without) alt(ernative)? text/i).first()).toBeVisible({
    timeout: 3_000,
  })
  await expect(page.getByText(/(skip|jump)/i).first()).toBeVisible()
  await builder.save()
  await author.api.post(`/tutorials/${made.id}/submit`)
  const review = await openAs((await newPerson('editor')).session)
  await Builder.open(review, made.id)
  await expect(review.getByText(/(no|missing|without) alt(ernative)? text/i).first()).toBeVisible()
})
