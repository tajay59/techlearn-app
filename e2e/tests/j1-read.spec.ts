// J-1: read without an account. Home, banners, tracks, a tutorial, the place
// remembered on the device, page titles, and no requests to other sites.
// The cases are in docs/testing/cases/ (reading, learning, platform).
import { expectAccessible } from '../helpers/a11y.ts'
import { Api } from '../helpers/api.ts'
import { expectClip } from '../helpers/media.ts'
import { expect, test, watchOf, type Page } from '../helpers/test.ts'

const TUTORIAL = { slug: 'seed-published-tutorial', title: 'Seed published tutorial' }
const EVERY_BLOCK = { slug: 'seed-every-block', title: 'Seed every block' }
const LIVE = { slug: 'seed-live-data', title: 'Seed live data' }

const block = (page: Page, id: string) => page.locator(`[data-block-id="${id}"]`)
const progress = (page: Page) => page.getByRole('progressbar', { name: /^Reading progress/ })

async function openTutorial(page: Page, { slug, title }: { slug: string; title: string }) {
  await page.goto(`/tutorial/${slug}`)
  await expect(page.getByRole('heading', { level: 1, name: title })).toBeVisible()
}

/** Every published tutorial, newest first, as the API lists them. */
async function published(): Promise<{ slug: string; title: string; category: string }[]> {
  const api = await Api.as()
  const all = await api.get('/tutorials/published?per_page=100')
  await api.close()
  return all.data
}

test('TC-READ-01 Read a published tutorial without an account @phone', async ({ page }) => {
  await page.goto('/learn')
  await expect(page.getByRole('heading', { level: 1, name: 'Tutorials' })).toBeVisible()
  await expectAccessible(page, 'learn')
  // The seed's tutorial may be on the second page: other tests publish too.
  const link = page.getByRole('link', { name: TUTORIAL.title, exact: true })
  await expect(async () => {
    if (!(await link.isVisible()))
      await page
        .getByRole('navigation', { name: 'Pages' })
        .getByRole('link', { name: 'Next' })
        .click()
    await expect(link).toBeVisible({ timeout: 2_000 })
  }).toPass()
  await link.click()

  await expect(page).toHaveURL(`/tutorial/${TUTORIAL.slug}`)
  await expect(page.getByRole('heading', { level: 1, name: TUTORIAL.title })).toBeVisible()
  const shown = page.locator('[data-block-id]')
  await expect(shown).toHaveCount(10)
  for (let n = 1; n <= 10; n++) {
    await shown.nth(n - 1).scrollIntoViewIfNeeded()
    await expect(shown.nth(n - 1)).toContainText(`part ${n}.`)
  }
  await expect(page.getByText('Tutorial complete!')).toBeVisible()

  const bar = page.getByRole('navigation', { name: 'Tutorial navigation' })
  await expect(bar.getByRole('link', { name: 'All tutorials', exact: true })).toBeVisible()
  await expect(progress(page)).toHaveAccessibleName('Reading progress: 100%')
  await expect(page.getByRole('link', { name: 'Edit' })).toHaveCount(0)
  await expect(page.getByRole('link', { name: /sign in/i })).toHaveCount(0)
  await expect(page.getByRole('alert')).toHaveCount(0)
  await expectAccessible(page, 'tutorial')
})

test('TC-READ-02 Every block type renders for a reader @phone', async ({ page }) => {
  test.slow()
  await openTutorial(page, EVERY_BLOCK)

  const shows = async (id: string, ...texts: (string | RegExp)[]) => {
    await block(page, id).scrollIntoViewIfNeeded()
    for (const text of texts) await expect(block(page, id)).toContainText(text)
  }
  await shows('hero', 'Every block on one page', 'Go to the quiz')
  await shows('section', '01', 'Text blocks')
  await expect(block(page, 'heading').getByRole('heading', { level: 3 })).toHaveText('A heading')
  await shows('paragraph', 'an ohm sign, Ω')
  await shows('callout', 'Careful', 'Disconnect the battery')
  await shows('note', 'Colour bands', 'closest band')

  await shows('image', 'A 220 ohm resistor')
  const picture = block(page, 'image').getByRole('img', {
    name: 'A resistor with four colour bands',
  })
  await expect
    .poll(() => picture.evaluate((i: HTMLImageElement) => i.naturalWidth))
    .toBeGreaterThan(0)

  await shows('video-external', 'A video on another site')
  await expect(block(page, 'video-external').locator('iframe')).toHaveAttribute(
    'src',
    /^https:\/\/www\.youtube-nocookie\.com\/embed\//,
  )
  await shows('video-own', 'Our own five-second clip')
  await expectClip(block(page, 'video-own').locator('video'))

  await shows('table', 'Resistor values')
  await expect(block(page, 'table').getByRole('row')).toHaveCount(4)
  await shows('pdf', 'The datasheet')
  await expect(block(page, 'pdf').locator('canvas')).toBeVisible({ timeout: 20_000 })
  await shows('download', 'Download the datasheet')
  await shows('carousel', 'First slide')

  await shows('code', 'ohm.py', 'print(volts / ohms)')
  // Highlighted: the words of the code have colours of their own.
  await expect(block(page, 'code').locator('pre span[style*="color"]').first()).toBeVisible()
  await shows('annotated', 'blink.ino', 'pinMode(13, OUTPUT)', 'The LED pin')
  await shows('serial', '9600')
  await block(page, 'mermaid').scrollIntoViewIfNeeded()
  await expect(block(page, 'mermaid').locator('svg').first()).toBeVisible({ timeout: 20_000 })
  await shows('mermaid', 'Sensor')
  await shows('math', 'Ohm’s law')
  await expect(block(page, 'math').locator('.katex')).toBeVisible()
  await block(page, 'html').scrollIntoViewIfNeeded()
  const embed = block(page, 'html').frameLocator('iframe').frameLocator('iframe')
  await embed.getByRole('button', { name: 'Add one' }).click()
  await expect(embed.locator('#n')).toHaveText('1')

  await shows('quiz', 'Check yourself', 'What is the unit of resistance?', 'The ohm')
  await shows('poll', 'Which board do you use?', 'Raspberry Pi')
  await block(page, 'hotspot').scrollIntoViewIfNeeded()
  await expect(
    block(page, 'hotspot').getByRole('img', { name: 'The parts of a resistor' }),
  ).toBeVisible()
  await shows('comparison', 'Two boards', 'Uno', 'Nano', '32')
  await shows('flashcards', 'Symbols', 'Ω')
  await shows('procedure', 'Light the LED', 'Place the resistor')
  await shows('tabs', 'Windows', 'run the installer')
  await shows('accordion', 'Why a resistor?')
  await shows('timeline', 'First light', '1962')
  await shows('button', 'See the parts')
  await shows('mqtt-chart', 'Temperature over time')
  await shows('mqtt-value', 'Temperature now')
  await shows('mqtt-gauge', 'Temperature gauge')
  await shows('sensor-feed', 'Readings')
  for (const kind of ['electronics', 'physics', 'embedded', 'signal', 'weather', 'control']) {
    await block(page, `sim_${kind}`).scrollIntoViewIfNeeded()
    await expect(block(page, `sim_${kind}`).locator('iframe')).toHaveAttribute('src', /^https:/)
  }
  // Not one of them is a type the page doesn't know, or a part that failed.
  await expect(page.locator('main').first()).not.toContainText(
    /something went wrong|undefined|\[object/i,
  )
  await expectAccessible(page, 'tutorial with every block')
})

test('TC-READ-04 The home page shows banners, featured tutorials and tracks @phone', async ({
  openAs,
}) => {
  // With motion allowed, as most people have it: the slides move by themselves.
  const page = await openAs(undefined, { reducedMotion: 'no-preference' })
  await page.goto('/')
  const banner = page.getByRole('region', { name: 'Featured' })
  const slides = [
    'Every block on one page',
    'Start with one resistor',
    'Send your first reading',
    'Seed resistor pack',
    'Seed temperature sensor',
  ]
  await expect(banner.getByRole('article')).toContainText(slides[0])
  await expect(banner.getByText('01 / 05')).toBeVisible()
  await expect(banner.getByRole('article')).toContainText(slides[1], { timeout: 15_000 })
  await banner.getByRole('button', { name: 'Pause slides' }).click()
  for (const title of [...slides.slice(2), slides[0]]) {
    await banner.getByRole('button', { name: 'Next slide' }).click()
    await expect(banner.getByRole('article')).toContainText(title)
  }

  await expect(page.getByRole('heading', { name: 'Just published' })).toBeVisible()
  const titles = new Set((await published()).map(t => t.title))
  const cards = page.locator('main a[href^="/tutorial/"] h3, a[href^="/tutorial/"] h3')
  await expect(cards.first()).toBeVisible()
  for (const title of await cards.allInnerTexts()) expect(titles).toContain(title)

  await expect(page.getByRole('heading', { name: 'Pick a track' })).toBeVisible()
  const track = page
    .getByRole('link', { name: /Seed electronics/ })
    .filter({ hasText: 'Circuits and parts' })
  await expect(track).toHaveAttribute('href', '/search?track=seed-electronics')
  for (const status of ['draft', 'in-review', 'approved', 'archived'])
    await expect(page.getByText(`Seed ${status} tutorial`)).toHaveCount(0)
  await expectAccessible(page, 'home')
})

test('TC-READ-05 Home links lead where they say @phone', async ({ page }) => {
  await page.goto('/')
  const banner = page.getByRole('region', { name: 'Featured' })
  await banner.getByRole('link', { name: 'Read the tutorial' }).click()
  await expect(page).toHaveURL(`/tutorial/${EVERY_BLOCK.slug}`)
  await expect(page.getByRole('heading', { level: 1, name: EVERY_BLOCK.title })).toBeVisible()
  await page.goBack()

  const newest = page.getByRole('heading', { name: 'Just published' }).locator('xpath=../..')
  const card = newest
    .getByRole('link')
    .filter({ has: page.locator('h3') })
    .first()
  const title = await card.locator('h3').innerText()
  await card.click()
  await expect(page.getByRole('heading', { level: 1, name: title })).toBeVisible()
  await page.goBack()

  await page.getByRole('link').filter({ hasText: 'Sensors that send readings' }).click()
  await expect(page).toHaveURL(/\/search/)
  // The seed keeps this track to its five lessons, and no test adds to it.
  await expect(page.getByRole('link').filter({ hasText: /Seed lesson \d/ })).toHaveCount(5)
  await expect(page.getByText('5 results')).toBeVisible()
  await expectAccessible(page, 'search results')
})

test('TC-READ-06 Learn filters by track and shows difficulty @phone', async ({ page }) => {
  await page.goto('/learn')
  const tracks = page.getByRole('navigation', { name: 'Tracks' })
  const all = tracks.getByRole('link', { name: /^All/ })
  const track = tracks.getByRole('link', { name: /^Seed networking/ })
  await expect(all).toHaveText(/All\s*\d+/)
  await track.click()

  await expect(page.getByRole('heading', { level: 2, name: 'Seed networking' })).toBeVisible()
  const cards = page.locator('a[href^="/tutorial/"]').filter({ has: page.locator('h3') })
  const lessons = async () => {
    await expect(cards).toHaveCount(5)
    for (const card of await cards.all()) {
      await expect(card.locator('h3')).toHaveText(/^Seed lesson \d$/)
      await expect(card).toContainText('beginner')
    }
    await expect(page.getByText('5 tutorials', { exact: true })).toBeVisible()
  }
  await lessons()
  await expect(track).toHaveText(/5/)
  const library = Number(/\d+/.exec(await all.innerText())![0])
  expect(library).toBeGreaterThan(5)

  await page.reload()
  await lessons()
  await cards.first().click()
  await expect(page).toHaveURL(/\/tutorial\/seed-lesson-/)
  await page.goBack()
  await lessons()

  await all.click()
  await expect(page.getByRole('heading', { level: 2, name: 'All tutorials' })).toBeVisible()
  await expect(page.getByText(/^1–12 of \d+$/)).toBeVisible()
})

test('TC-READ-07 Learn pages through long lists', async ({ page }) => {
  // One track, so that what other tests publish meanwhile doesn't move the list.
  await page.goto('/learn?category=Seed+electronics')
  const titles = page.locator('a[href^="/tutorial/"] h3')
  const range = (text: RegExp) => expect(page.getByText(text)).toBeVisible()
  await range(/^1–12 of \d+$/)
  const seen = await titles.allInnerTexts()
  const total = Number(/of (\d+)/.exec(await page.getByText(/^1–12 of \d+$/).innerText())![1])
  while (seen.length < total) {
    await page
      .getByRole('navigation', { name: 'Pages' })
      .getByRole('link', { name: 'Next' })
      .click()
    await range(new RegExp(`^${seen.length + 1}–\\d+ of ${total}$`))
    seen.push(...(await titles.allInnerTexts()))
  }
  expect(new Set(seen).size, 'each tutorial once').toBe(total)
  const expected = (await published()).filter(t => t.category === 'Seed electronics')
  expect(seen).toEqual(expected.map(t => t.title))
})

test('TC-READ-12 A tutorial becomes one column on a phone @phone', async ({ page }) => {
  test.slow()
  const boxes = () =>
    page.locator('[data-block-id]').evaluateAll(all =>
      all.map(e => {
        const { left, top, right, bottom } = e.getBoundingClientRect()
        return { id: (e as HTMLElement).dataset.blockId!, left, top, right, bottom }
      }),
    )
  await page.setViewportSize({ width: 360, height: 800 })
  await openTutorial(page, EVERY_BLOCK)
  // Every block drawn: some are filled only when they come into view.
  for (const one of await page.locator('[data-block-id]').all()) await one.scrollIntoViewIfNeeded()
  const small = await boxes()
  for (const [i, box] of small.entries()) {
    expect(box.left, box.id).toBeCloseTo(small[0].left, 0)
    expect(box.right, box.id).toBeCloseTo(small[0].right, 0)
    if (i) expect(box.top, box.id).toBeGreaterThanOrEqual(small[i - 1].bottom)
  }
  const wide = await page.evaluate(() => document.documentElement.scrollWidth)
  expect(wide, 'the page scrolls sideways').toBeLessThanOrEqual(360)

  await page.setViewportSize({ width: 1280, height: 800 })
  await expect(async () => {
    const large = Object.fromEntries((await boxes()).map(b => [b.id, b]))
    expect(large.note.top).toBeCloseTo(large.callout.top, 0)
    expect(large.note.left).toBeGreaterThanOrEqual(large.callout.right)
  }).toPass({ timeout: 10_000 })
})

test('TC-READ-14 Each page has its own title', async ({ page }) => {
  await page.goto('/')
  await expect(page).toHaveTitle('TechLearn · tutorials for electronics, IoT and software')
  await page.goto('/learn')
  await expect(page).toHaveTitle('Tutorials · techlearn')
  await page.goto('/shop')
  await expect(page).toHaveTitle(/shop|parts/i)
  await page.goto(`/tutorial/${TUTORIAL.slug}`)
  await expect(page).toHaveTitle(`${TUTORIAL.title} · techlearn`)
})

/** Read the long tutorial as far as its fifth part, about halfway. */
async function readHalf(page: Page): Promise<number> {
  await openTutorial(page, TUTORIAL)
  for (const n of [2, 3, 4, 5]) await block(page, `part-${n}`).scrollIntoViewIfNeeded()
  await expect
    .poll(async () => Number(await progress(page).getAttribute('aria-valuenow')))
    .toBeGreaterThanOrEqual(50)
  return Number(await progress(page).getAttribute('aria-valuenow'))
}

test('TC-LRN-01 An anonymous reader resumes where they stopped @phone', async ({ page }) => {
  const read = await readHalf(page)
  expect(read).toBeLessThan(90)
  await page.getByRole('link', { name: 'All tutorials', exact: true }).click()
  await expect(page).toHaveURL('/learn')
  await openTutorial(page, TUTORIAL)
  await expect(page.getByText(`Resuming at ${read}%`)).toBeAttached()
  await expect(progress(page)).toHaveAttribute('aria-valuenow', String(read))
  await expect(block(page, `part-${read / 10}`)).toBeInViewport()
})

test('TC-LRN-02 Home offers to resume the last tutorial @phone', async ({ page }) => {
  await openTutorial(page, { slug: 'seed-lesson-2', title: 'Seed lesson 2' })
  await expect(progress(page)).toHaveAttribute('aria-valuenow', '100')
  const read = await readHalf(page)
  await page.goto('/')
  const resume = page.getByRole('link', { name: /Continue where you left off/ })
  await expect(page.getByRole('heading', { name: 'Just published' })).toBeVisible()
  test.fail(true, 'TPF-6: Home offers it only to someone signed in')
  await expect(resume).toContainText(TUTORIAL.title)
  await expect(resume).toContainText(`${read}% read`)
  await resume.click()
  await expect(page).toHaveURL(`/tutorial/${TUTORIAL.slug}`)
  await expect(block(page, `part-${read / 10}`)).toBeInViewport()
})

test('TC-LRN-03 Clearing the browser’s data forgets the place @phone', async ({ page, openAs }) => {
  const sent: string[] = []
  page.on('request', r => {
    // Each page first asks whether someone is signed in; that isn't the reading.
    if (r.method() !== 'GET' && !r.url().endsWith('/auth/refresh'))
      sent.push(`${r.method()} ${r.url()}`)
  })
  await readHalf(page)
  await page.close()

  const later = await openAs()
  await openTutorial(later, TUTORIAL)
  await expect(block(later, 'part-1')).toBeVisible()
  await expect(later.getByText(/Resuming at/)).toHaveCount(0)
  expect(await later.evaluate(() => window.scrollY)).toBe(0)
  expect(sent, 'the reading reached the server').toEqual([])
})

test('TC-PLT-01 Nothing a reader needs is behind an account', async ({ page }) => {
  test.slow()
  const seeds = (await published()).filter(t => t.slug.startsWith('seed-'))
  expect(seeds.length).toBeGreaterThan(12)
  const price = /\b(subscri(be|ption)|free trial|premium|upgrade|paywall)\b/i
  for (const { slug, title } of seeds) {
    await openTutorial(page, { slug, title })
    await expect(page.locator('[data-block-id]').first()).toBeVisible()
    await expect(page.locator('body')).not.toContainText(price)
    // The one block that offers to sign in says why.
    const asks = await page.getByRole('link', { name: /sign in/i }).allInnerTexts()
    if (
      slug !== EVERY_BLOCK.slug &&
      slug !== 'seed-page-of-version-1-1' &&
      slug !== 'seed-page-of-version-1-3'
    )
      expect(asks, slug).toEqual([])
  }
  for (const [path, heading] of [
    ['/', /Learn electronics/],
    ['/learn', 'Tutorials'],
    ['/search', 'Search tutorials'],
    ['/shop', /Parts for following the tutorials/],
  ] as const) {
    await page.goto(path)
    await expect(page.getByRole('heading', { level: 1, name: heading })).toBeAttached()
    await expect(page.locator('body')).not.toContainText(price)
    await expect(page).toHaveURL(path)
  }
  await expect(page.getByText('Seed resistor pack')).toBeVisible()
  await expectAccessible(page, 'shop')

  // A quiz can be answered, and marked, without an account.
  await openTutorial(page, EVERY_BLOCK)
  const quiz = block(page, 'quiz')
  await quiz.getByRole('button', { name: 'The ohm' }).click()
  await quiz.getByRole('button', { name: 'A voltage' }).click()
  await quiz.getByRole('button', { name: 'Check answers' }).click()
  await expect(quiz).toContainText('100%')
})

test('TC-PLT-08 Motion can be reduced', async ({ page }) => {
  // The setting is on in every test (playwright.config.ts); see TC-READ-04 for off.
  await page.clock.install()
  await page.goto('/')
  const banner = page.getByRole('region', { name: 'Featured' })
  await expect(banner.getByText(/01 \/ 05 · paused/)).toBeVisible()
  await page.clock.runFor(30_000)
  await expect(banner.getByText(/01 \/ 05 · paused/)).toBeVisible()
  // Whoever wants it can still set it going, with the keyboard.
  await banner.getByRole('button', { name: 'Play slides' }).press('Enter')
  await expect(banner.getByRole('button', { name: 'Pause slides' })).toBeVisible()

  await openTutorial(page, EVERY_BLOCK)
  await expect(block(page, 'hero')).toContainText('Every block on one page')
  const moving = await block(page, 'hero').evaluate(
    e => e.getAnimations({ subtree: true }).filter(a => a.playState === 'running').length,
  )
  expect(moving).toBe(0)
})

test('TC-PLT-09 Pages load nothing from other sites by default @phone', async ({ page }) => {
  for (const path of ['/', '/learn', '/search', '/shop']) {
    await page.goto(path)
    await expect(page.getByRole('heading', { level: 1 })).toBeAttached()
    await page.waitForLoadState('networkidle')
  }
  await openTutorial(page, LIVE)
  await expect(block(page, 'value')).toContainText('Temperature now')
  await block(page, 'chart').scrollIntoViewIfNeeded()
  expect(watchOf(page).outside).toEqual([])
})

test('TC-PLT-12 The API reference is public and loads nothing from other sites', async ({
  page,
}) => {
  const refused: string[] = []
  page.on('console', m => {
    if (m.type() === 'error') refused.push(m.text())
  })
  await page.goto('/')
  await page.locator('footer').getByRole('link', { name: 'API', exact: true }).click()
  await expect(page).toHaveURL('/developers/api/')
  await expect(page.getByRole('heading', { level: 1, name: 'TechLearn API' })).toBeVisible()
  await expect(page.getByText(/^Contract \d+\.\d+\.\d+$/)).toBeVisible()
  await expectAccessible(page, 'api-reference')

  refused.length = 0 // from here on, only the reference's own pages
  await page.getByRole('link', { name: 'Auth Service' }).click()
  // Redoc draws an operation when a reader gets to it.
  const operations = page.getByRole('link', { name: 'auth', exact: true })
  await expect(operations).toBeVisible({ timeout: 20_000 })
  await page.getByRole('link', { name: 'Skip to content' }).press('Enter')
  await expect(page.locator('#main')).toBeFocused()
  await expect(page).toHaveURL('/developers/api/auth-svc/')
  await operations.click()
  await page.getByRole('link', { name: 'Sign in post' }).click()
  await expect(page.getByRole('heading', { level: 3, name: /Sign in$/ })).toBeVisible()
  // A click on a text leaves the focus there, so Tab goes on from it.
  await page.getByText('anyone, no sign-in needed').first().click()
  await expect(page.locator('#main')).not.toBeFocused()

  const bar = page.getByRole('navigation', { name: 'API reference' })
  await bar.getByRole('link', { name: 'Events' }).click()
  await expect(page.getByText('tutorial.saved').first()).toBeVisible({ timeout: 20_000 })
  await bar.getByRole('link', { name: 'Guide' }).click()
  await expect(page.getByRole('heading', { name: '5. Errors' })).toBeVisible()
  await expectAccessible(page, 'api-guide')
  await bar.getByRole('link', { name: 'Changelog' }).click()
  await expect(page.getByRole('heading', { level: 1, name: 'Changelog' })).toBeVisible()

  // A shortened address leads to the overview.
  for (const address of ['/developers', '/developers/']) {
    await page.goto(address)
    await expect(page).toHaveURL('/developers/api/')
  }

  expect(watchOf(page).outside).toEqual([])
  expect(refused).toEqual([])
})

test('TC-PLT-13 An open tab says when it needs a reload', async ({ page }, info) => {
  await page.goto('/learn')
  await expect(page.getByRole('heading', { level: 1, name: 'Tutorials' })).toBeVisible()
  // What Vite reports when a file of the old version is gone from the server
  const miss = () => page.evaluate(() => window.dispatchEvent(new Event('vite:preloadError')))
  await miss()
  const bar = page.getByRole('status').filter({ hasText: 'reload the page' })
  const buttons = bar.getByRole('button')
  for (const width of [1280, 390, 320]) {
    await page.setViewportSize({ width, height: 700 })
    await expect(bar.getByText('Part of this page couldn’t be loaded.')).toBeInViewport({
      ratio: 1,
    })
    for (const button of await buttons.all()) {
      await expect(button).toBeInViewport({ ratio: 1 })
      expect((await button.boundingBox())!.height).toBeGreaterThanOrEqual(44)
    }
    await info.attach(`new version ${width}`, {
      body: await page.screenshot(),
      contentType: 'image/png',
    })
  }
  await expect(buttons).toHaveText(['Reload', 'Not now'])
  await expect(buttons.first()).not.toHaveCSS('background-color', 'rgba(0, 0, 0, 0)')
  await expectAccessible(page, 'new version notice')

  await buttons.nth(1).click()
  await expect(buttons).toHaveCount(0)
  await miss()
  const loaded = page.waitForEvent('load')
  await buttons.first().click()
  await loaded
  await expect(page.getByRole('heading', { level: 1, name: 'Tutorials' })).toBeVisible()
  await expect(buttons).toHaveCount(0)
})
