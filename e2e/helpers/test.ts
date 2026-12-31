import { readFile } from 'node:fs/promises'
import {
  test as base,
  expect,
  type BrowserContext,
  type BrowserContextOptions,
  type Page,
} from '@playwright/test'
import {
  createPerson,
  seedPerson,
  signIn,
  type Person,
  type Role,
  type Session,
} from './accounts.ts'
import { Api } from './api.ts'
import { BASE_URL, clientAddress, inWebKit } from './env.ts'
import { ADMIN_FILE } from './global-setup.ts'
import { createTutorial, type Tutorial } from './tutorials.ts'

/** What a browser window did that a person wouldn't see. */
export interface Watch {
  /** Addresses of other sites the page asked for. They were refused. */
  outside: string[]
  /** Scripts that ended with an error nobody caught. */
  errors: string[]
}

const watches = new WeakMap<BrowserContext, Watch>()
export const watchOf = (page: Page): Watch => watches.get(page.context())!

/**
 * Keep the window to TechLearn: the tests mustn't depend on YouTube or a
 * simulation site, or send them traffic. And note uncaught errors.
 */
async function watch(context: BrowserContext): Promise<Watch> {
  const seen: Watch = { outside: [], errors: [] }
  watches.set(context, seen)
  const home = new URL(BASE_URL).host
  const outside = (url: URL) => /^(https?|wss?):$/.test(url.protocol) && url.host !== home
  if (inWebKit(context)) {
    // Once requests are routed, WebKit loses those that a page sends as it goes
    // away, such as the one that gives an editing lock back. So there the proxy
    // of playwright.config.ts refuses them.
    context.on('request', r => {
      if (outside(new URL(r.url()))) seen.outside.push(r.url())
    })
  } else {
    await context.route(outside, route => {
      seen.outside.push(route.request().url())
      return route.abort('blockedbyclient')
    })
  }
  context.on('weberror', e => seen.errors.push(`${e.page()?.url()}: ${e.error()}`))
  return seen
}

interface TestFixtures {
  /** Another person's browser, signed in if there is a session. Closed after the test. */
  openAs: (session?: Session, options?: BrowserContextOptions) => Promise<Page>
  /** A new person of this role with a session, for a test to do as it likes with. */
  newPerson: (role: Role) => Promise<{ person: Person; session: Session; api: Api }>
  /** A new tutorial of this author's (helpers/tutorials.ts), deleted after the test. */
  newTutorial: (author: Api, options?: Parameters<typeof createTutorial>[2]) => Promise<Tutorial>
  /** Delete this tutorial after the test: one that was made on the screen. */
  deleteLater: (id: string) => void
}

interface WorkerFixtures {
  /** The API as an admin of this worker's own. */
  admin: Api
}

export type Fixtures = TestFixtures & WorkerFixtures

export const test = base.extend<TestFixtures, WorkerFixtures>({
  extraHTTPHeaders: async ({}, use) => use({ 'X-Forwarded-For': clientAddress() }),

  context: async ({ context }, use) => {
    const seen = await watch(context)
    await use(context)
    expect(seen.errors, 'uncaught errors in the page').toEqual([])
  },

  openAs: async ({ browser }, use) => {
    const opened: BrowserContext[] = []
    await use(async (session, options) => {
      const context = await browser.newContext({
        extraHTTPHeaders: { 'X-Forwarded-For': clientAddress() },
        ...options,
      })
      opened.push(context)
      await watch(context)
      if (session) await context.addCookies(session.cookies)
      return context.newPage()
    })
    const errors = opened.flatMap(c => watches.get(c)!.errors)
    for (const context of opened) await context.close()
    expect(errors, 'uncaught errors in the page').toEqual([])
  },

  newPerson: async ({ admin }, use) => {
    const apis: Api[] = []
    await use(async role => {
      const person = await createPerson(admin, role)
      const session = await signIn(person)
      const api = await Api.as(session.token)
      apis.push(api)
      return { person, session, api }
    })
    for (const api of apis) await api.close()
  },

  // The lists of the Dashboard and the admin pages stop at 200 tutorials, the
  // oldest first (docs/testing/README.md, TPF-9), so none are left behind.
  deleteLater: async ({ admin }, use) => {
    const ids: string[] = []
    await use(id => void ids.push(id))
    for (const id of ids) {
      // Only an archived tutorial can be deleted, and it can be archived once.
      const { status } = await admin.get(`/tutorials/${id}`)
      if (status !== 'archived') await admin.post(`/tutorials/${id}/archive`)
      await admin.delete(`/tutorials/${id}`)
    }
  },

  newTutorial: async ({ admin, deleteLater }, use) => {
    await use(async (author, options) => {
      const made = await createTutorial(author, admin, options)
      deleteLater(made.id)
      return made
    })
  },

  admin: [
    async ({}, use) => {
      // The token from global-setup.ts lasts 15 minutes. A worker that starts
      // later (each failure starts a new one) signs in for itself.
      const { token, at } = JSON.parse(await readFile(ADMIN_FILE, 'utf8'))
      const fresh = Date.now() - at < 12 * 60_000
      const first = await Api.as(fresh ? token : (await signIn(seedPerson('admin'))).token)
      const own = await createPerson(first, 'admin')
      await first.close()
      const signInAgain = async () => (await signIn(own)).token
      const api = await Api.as(await signInAgain(), signInAgain)
      await use(api)
      await api.close()
    },
    { scope: 'worker' },
  ],
})

export { expect }
export type { Page }
