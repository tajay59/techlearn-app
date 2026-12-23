// J-4, the limits of what authors put on a page: embeds, simulations and text.
// The cases are in docs/testing/cases/platform.md (PLT-2).
import type { Locator } from '@playwright/test'
import { Api } from '../helpers/api.ts'
import { Builder } from '../helpers/builder.ts'
import { BASE_URL, unique } from '../helpers/env.ts'
import { expect, test, watchOf } from '../helpers/test.ts'
import { savePage, type Block } from '../helpers/tutorials.ts'

const embed = (id: string, html: string, js = ''): Block => ({
  id,
  type: 'html_embed',
  props: { html, css: '', js, height: '160px' },
})
/** Where an embed's own code runs: a frame inside a frame. */
const inside = (block: Locator) => block.frameLocator('iframe').frameLocator('iframe')

const ELSEWHERE = 'https://elsewhere.example.com'

/** Tries each thing in turn and writes down what came of it. */
const ATTEMPTS = `
const attempts = {
  cookie: () => document.cookie,
  storage: () => localStorage.length,
  page: () => parent.document.title,
  outer: () => top.document.title,
  account: () => fetch('/api/v1/auth/me'),
  progress: () => fetch('/api/v1/progress'),
  leave: () => { top.location = '/shop' },
  request: () => fetch('${ELSEWHERE}/request'),
  picture: () => new Promise((ok, no) => {
    const i = new Image(); i.onload = ok; i.onerror = no; i.src = '${ELSEWHERE}/picture.png'
  }),
}
const out = document.getElementById('out')
;(async () => {
  for (const [name, attempt] of Object.entries(attempts)) {
    let result = 'refused'
    try { await attempt(); result = 'done' } catch {}
    out.append(name + ': ' + result + '; ')
  }
  out.append('finished')
})()`

/** Goes to another site, if it may, when the reader presses Go. */
const leaving = (how: string) => `
document.getElementById('go').onclick = () => { out.textContent = 'tried'; ${how} }`

test('TC-PLT-02 An HTML embed can’t reach the reader’s account', async ({
  newPerson,
  newTutorial,
  openAs,
}) => {
  const api = await Api.as()
  const [{ media_url: picture }] = (await api.get('/settings/banners')).filter(
    (b: { media_url?: string }) => b.media_url?.startsWith('/media/'),
  )
  await api.close()
  const author = await newPerson('author')
  const out = '<p id="out"></p>'
  const about = '<p id="out">waiting</p><button id="go">Go</button>'
  const made = await newTutorial(author.api, {
    status: 'published',
    blocks: [
      embed('tries', out, ATTEMPTS),
      embed(
        'link',
        `${about}<a id="away" href="${ELSEWHERE}/link">Away</a>`,
        leaving("document.getElementById('away').click()"),
      ),
      embed('address', about, leaving(`location.href = '${ELSEWHERE}/address'`)),
      embed(
        'section',
        `<a href="#section">To the section</a><img src="${picture}" alt="From the library" height="20">
         <div style="height: 900px"></div><h2 id="section">The section</h2>`,
      ),
    ],
  })

  const page = await openAs((await newPerson('student')).session)
  await page.goto(`/tutorial/${made.slug}`)
  const block = (id: string) => page.locator(`[data-block-id="${id}"]`)
  const tried = inside(block('tries')).locator('#out')
  await expect(tried).toContainText('finished')
  const results = Object.fromEntries(
    (await tried.innerText())
      .split('; ')
      .filter(r => r.includes(':'))
      .map(r => r.split(': ')),
  )
  // Setting top.location may do nothing rather than fail; the address below shows it.
  delete results.leave
  expect(results).toEqual({
    cookie: 'refused',
    storage: 'refused',
    page: 'refused',
    outer: 'refused',
    account: 'refused',
    progress: 'refused',
    request: 'refused',
    picture: 'refused',
  })

  for (const id of ['link', 'address']) {
    await block(id).scrollIntoViewIfNeeded()
    await inside(block(id)).getByRole('button', { name: 'Go' }).click()
    // The frame stays, or the browser empties it. It doesn't go anywhere.
    const text = inside(block(id)).locator('#out')
    await expect
      .poll(async () => ((await text.count()) ? await text.textContent() : 'gone'))
      .toMatch(/tried|gone/)
  }
  await expect(page).toHaveURL(`/tutorial/${made.slug}`)

  await expect(block('tries').locator('iframe')).toHaveAttribute('sandbox', 'allow-scripts')
  await expect(block('tries').frameLocator('iframe').locator('iframe')).toHaveAttribute(
    'sandbox',
    'allow-scripts',
  )

  await block('section').scrollIntoViewIfNeeded()
  const own = inside(block('section'))
  await expect
    .poll(() =>
      own
        .getByAltText('From the library')
        .evaluate((i: HTMLImageElement) => i.complete && i.naturalWidth),
    )
    .toBeGreaterThan(0)
  await expect(own.locator('#section')).not.toBeInViewport()
  await own.getByRole('link', { name: 'To the section' }).click()
  await expect(own.locator('#section')).toBeInViewport()

  // Asked last, so that whatever was going to happen has.
  expect(watchOf(page).outside).toEqual([])
  expect(page.frames().filter(f => f.url().startsWith(ELSEWHERE))).toEqual([])
  await expect(page).toHaveURL(new RegExp(`/tutorial/${made.slug}$`))

  const builder = await Builder.open(await openAs((await newPerson('admin')).session), made.id)
  await builder.edit(builder.blocks.first())
  await expect(builder.drawer.getByPlaceholder('<div>Your HTML here</div>')).toBeVisible()
  await expect(builder.drawer.getByText(/always runs in a sandbox/)).toBeVisible()
})

test('TC-PLT-03 A simulation frame is held to the same limits', async ({
  page: reader,
  admin,
  newPerson,
  newTutorial,
}) => {
  const author = await newPerson('author')
  const site = `${unique()}.example.com`
  const simulation = (src: string): Block => ({
    id: 'simulation',
    type: 'sim_physics',
    props: { src, title: 'Ohm' },
  })
  const sites = async (change: (now: string[]) => string[]) => {
    const now = (await admin.get('/tutorials/simulation-sites')).sites
    await admin.put('/tutorials/simulation-sites', { sites: change(now) })
  }
  const made = await newTutorial(author.api)
  for (const refused of [
    `https://${site}/ohm`,
    'http://phet.colorado.edu/sims/html/ohms-law/latest/',
    `${BASE_URL}/learn`,
  ])
    await expect(savePage(author.api, made.id, [simulation(refused)]), refused).rejects.toThrow(
      /422/,
    )

  await sites(now => [...now, site])
  try {
    await savePage(author.api, made.id, [simulation(`https://${site}/ohm`)])
  } finally {
    await sites(now => now.filter(s => s !== site))
  }
  await author.api.post(`/tutorials/${made.id}/submit`)
  await admin.post(`/tutorials/${made.id}/approve`)
  await admin.post(`/tutorials/${made.id}/publish`)

  // Saved while its site was on the list, so it is still shown.
  await reader.goto(`/tutorial/${made.slug}`)
  const frame = reader.locator('[data-block-id="simulation"] iframe')
  await expect(frame).toHaveAttribute('src', `https://${site}/ohm`)
  await expect(frame).toHaveAttribute('sandbox', 'allow-scripts allow-forms')
  await expect(frame).toHaveAttribute('referrerpolicy', 'no-referrer')
  await expect.poll(() => watchOf(reader).outside).toContain(`https://${site}/ohm`)
})

test('TC-PLT-04 Text from authors can’t run scripts in the page', async ({
  page: reader,
  newPerson,
  newTutorial,
}) => {
  const markup = '<img src=x onerror=alert(1)><script>alert(1)</script>'
  const text = `Before ${markup} after`
  const said: string[] = []
  reader.on('dialog', async d => {
    said.push(d.message())
    await d.dismiss()
  })
  const author = await newPerson('author')
  const made = await newTutorial(author.api, {
    name: `Title ${markup}`,
    status: 'published',
    blocks: [
      { id: 'heading', type: 'heading', props: { text, level: 'h2' } },
      { id: 'paragraph', type: 'paragraph', props: { text } },
      { id: 'callout', type: 'callout', props: { variant: 'note', header: text, body: text } },
      {
        id: 'table',
        type: 'table',
        props: { columns: [{ key: 'a', label: 'A' }], rows: [{ a: text }] },
      },
      {
        id: 'quiz',
        type: 'quiz',
        props: {
          title: text,
          questions: [{ id: 'q', question_text: text, options: [{ text, correct: true }] }],
        },
      },
    ],
  })
  await reader.goto(`/tutorial/${made.slug}`)
  await expect(reader.getByRole('heading', { level: 1 })).toContainText('Title')
  const blocks = reader.locator('[data-block-id]')
  await expect(blocks).toHaveCount(5)
  for (let i = 0; i < 5; i++) {
    await blocks.nth(i).scrollIntoViewIfNeeded()
    await expect(blocks.nth(i)).toContainText('Before')
    await expect(blocks.nth(i)).toContainText('after')
  }
  // Shown as text, or a picture without its script.
  await expect(reader.locator('[onerror], [data-block-id] script')).toHaveCount(0)
  expect(said).toEqual([])
  // Every other site is refused in these tests (helpers/test.ts), and nothing
  // was asked of any: the page is safe without a clean-up library from elsewhere.
  expect(watchOf(reader).outside).toEqual([])
})
