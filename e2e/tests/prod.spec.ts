// After a deploy: is the live site up and whole (Test Strategy sections 4.4 and
// 9.5)? Read-only and without an account. These tests know nothing about the
// site's content, and don't use helpers/test.ts: they may not pretend to come
// from another address, or make anything. e2e/README.md says how to run them.
import { get } from 'node:https'
import { expect, test as base, type Page } from '@playwright/test'
import { BASE_URL, local } from '../helpers/env.ts'

const test = base.extend({
  context: async ({ context }, use) => {
    // Nothing but reading reaches the site from this browser. The app's own
    // attempt to renew a session is let through: without one it changes nothing.
    // What a tutorial's embedded video or simulation does is not our business.
    const writes: string[] = []
    const { origin } = new URL(BASE_URL)
    await context.route(`${origin}/**`, route => {
      const request = route.request()
      const path = new URL(request.url()).pathname
      if (['GET', 'HEAD', 'OPTIONS'].includes(request.method()) || path.endsWith('/auth/refresh'))
        return route.fallback()
      writes.push(`${request.method()} ${path}`)
      return route.abort()
    })
    const errors: string[] = []
    context.on('weberror', e => {
      if (e.error().stack?.includes(origin)) errors.push(String(e.error()))
    })
    await use(context)
    expect(writes, 'the pages tried to change something').toEqual([])
    expect(errors, 'uncaught errors in the page').toEqual([])
  },
})

const SOCKET = '/ws/mqtt?broker_id=verification&topic=verification/none'

/** The page of a published tutorial, reached as a reader does. */
async function openFirstTutorial(page: Page): Promise<string> {
  await page.goto('/learn')
  await expect(page.getByRole('heading', { level: 1, name: 'Tutorials' })).toBeVisible()
  const card = page
    .locator('a[href^="/tutorial/"]')
    .filter({ has: page.locator('h3') })
    .first()
  await expect(card).toBeVisible()
  const title = await card.getByRole('heading').innerText()
  await card.click()
  await expect(page.getByRole('heading', { level: 1, name: title })).toBeVisible()
  return title
}

test('The home page shows tutorials @prod', async ({ page }) => {
  const response = await page.goto('/')
  expect(response!.status()).toBe(200)
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
  await expect(page.locator('a[href^="/tutorial/"]').first()).toBeVisible()
  await expect(page.getByRole('link', { name: 'Sign in' }).first()).toBeVisible()
})

test('A published tutorial opens with its blocks @prod', async ({ page }) => {
  await openFirstTutorial(page)
  await expect(page.locator('[data-block-id]').first()).toBeVisible()
  await expect(page.getByRole('progressbar', { name: /^Reading progress/ })).toBeAttached()
})

test('Search finds a published tutorial @prod', async ({ page }) => {
  const title = await openFirstTutorial(page)
  await page.goto(`/search?q=${encodeURIComponent(title)}`)
  await expect(page.getByRole('heading', { level: 2, name: title }).first()).toBeVisible()
})

test('The sign-in page is ready @prod', async ({ page }) => {
  await page.goto('/login')
  await expect(page.getByLabel('Email')).toBeEditable()
  await expect(page.getByLabel('Password', { exact: true })).toBeEditable()
  await expect(page.getByRole('button', { name: 'Sign In' })).toBeVisible()
})

test('Live data connects @prod', async ({ page }) => {
  await page.goto('/')
  const opened = await page.evaluate(
    address =>
      new Promise(done => {
        const socket = new WebSocket(address)
        socket.onopen = () => {
          socket.close()
          done(true)
        }
        socket.onerror = () => done(false)
      }),
    SOCKET,
  )
  expect(opened).toBe(true)
})

test('The sockets refuse other sites and strangers @prod', async () => {
  /** The status a handshake gets: 101 opens the socket. */
  const handshake = (path: string, origin: string) =>
    new Promise<number>((done, fail) => {
      const request = get(`${BASE_URL}${path}`, {
        headers: {
          Connection: 'Upgrade',
          Upgrade: 'websocket',
          Origin: origin,
          'Sec-WebSocket-Version': '13',
          'Sec-WebSocket-Key': Buffer.from('techlearn-e2e-ok').toString('base64'),
        },
        rejectUnauthorized: !local,
        timeout: 15_000,
      })
      request.on('response', answer => {
        answer.resume()
        done(answer.statusCode!)
      })
      request.on('upgrade', (answer, socket) => {
        socket.destroy()
        done(answer.statusCode!)
      })
      request.on('timeout', () => request.destroy(new Error('no answer in 15 seconds')))
      request.on('error', fail)
    })
  expect(await handshake(SOCKET, new URL(BASE_URL).origin)).toBe(101)
  expect(await handshake(SOCKET, 'https://example.org')).toBe(403)
  expect(await handshake('/ws/notifications', new URL(BASE_URL).origin)).toBe(403)
})

test('The site’s answers and headers are in order @prod', async ({ request }) => {
  const home = await request.get('/')
  const headers = home.headers()
  expect(headers['content-security-policy']).toContain("frame-ancestors 'self'")
  expect(headers['x-frame-options']).toBe('SAMEORIGIN')
  expect(headers['x-content-type-options']).toBe('nosniff')
  for (const name of ['referrer-policy', 'permissions-policy'])
    expect(headers, name).toHaveProperty(name)
  // The server in front of the stack adds this one; the test stack has none.
  if (!local) expect(headers).toHaveProperty('strict-transport-security')

  expect(await (await request.get('/healthz')).text()).toContain('ok')
  expect((await request.get('/tutorial/does-not-exist')).status(), 'the app’s own 404').toBe(200)
  for (const path of [
    '/health',
    '/settings/theme',
    '/settings/banners',
    '/tracks',
    '/tutorials/public/stats',
    '/tutorials/published',
  ])
    expect((await request.get(`/api/v1${path}`)).status(), path).toBe(200)
  expect((await request.get('/api/v1/tutorials')).status(), 'needs a token').toBe(401)
  const media = await request.get('/media/does-not-exist')
  expect(media.headers()['content-type'], 'answered by the media service').not.toContain('html')
})
