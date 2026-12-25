// One part of the stack stops at a time, and readers go on reading (TRD AVL-5,
// Test Strategy section 4.1). These tests need the stack to themselves: they
// are a project of their own, which scripts/ci/browser-tests.sh runs last, one
// test after another.
import { signIn } from '../helpers/accounts.ts'
import { Api } from '../helpers/api.ts'
import { freshFile } from '../helpers/files.ts'
import { livePage, seedBroker, Sensor } from '../helpers/live.ts'
import { about, noticesOf } from '../helpers/notices.ts'
import { block, openTutorial } from '../helpers/reading.ts'
import { startParts, stopPart } from '../helpers/stack.ts'
import { expect, test, type Fixtures, type Page } from '../helpers/test.ts'
import { expectSearch, paragraph, type Tutorial } from '../helpers/tutorials.ts'
import { unique } from '../helpers/env.ts'

test.describe.configure({ mode: 'default', timeout: 300_000 })

/** What a part does, seen from outside. Each is done once while the part is
 *  down, if `during` is there, and must work again after it is back. */
interface Work {
  during?: () => Promise<void>
  after: () => Promise<void>
}
type Tools = Pick<Fixtures, 'admin' | 'newPerson' | 'newTutorial' | 'openAs'>
type Task = (tools: Tools, tutorial: Tutorial & { topic: string }) => Promise<Work>

const SOON = { timeout: 90_000 }

/** Someone signs in. */
const signingIn: Task = async ({ newPerson }) => {
  const { person } = await newPerson('student')
  return {
    after: () =>
      expect(async () => {
        const api = await Api.as((await signIn(person)).token)
        expect((await api.get('/progress')).data).toEqual([])
        await api.close()
      }).toPass(SOON),
  }
}

/** An editor hears of a tutorial that was submitted while the part was down. */
const notifying: Task = async ({ newPerson, newTutorial }) => {
  const author = await newPerson('author')
  const editor = await newPerson('editor')
  const heard = async ({ title }: Tutorial) =>
    expect
      .poll(async () => about(await noticesOf(editor.api), title), SOON)
      .toEqual([`"${title}" has been submitted for review.`])
  const [first, second] = [await newTutorial(author.api), await newTutorial(author.api)]
  return {
    during: () => author.api.post(`/tutorials/${first.id}/submit`),
    after: async () => {
      await heard(first)
      await author.api.post(`/tutorials/${second.id}/submit`)
      await heard(second)
    },
  }
}

/** An uploaded video gets converted: also one from while the part was down, if
 *  `during`. */
const converting =
  (during: boolean): Task =>
  async ({ newPerson }) => {
    const { api } = await newPerson('author')
    const ids: string[] = []
    const upload = async () => void ids.push(await api.upload(await freshFile('clip.mp4')))
    return {
      during: during ? upload : undefined,
      after: async () => {
        await upload()
        for (const id of ids)
          await expect
            .poll(async () => (await api.get(`/assets/${id}`)).transcode_status, SOON)
            .toBe('ready')
      },
    }
  }

/** A tutorial that was published while the part was down can be found. */
const searching: Task = async ({ newPerson, newTutorial, openAs }) => {
  const { api } = await newPerson('author')
  const page = await openAs()
  const made: Tutorial[] = []
  const publish = async () => void made.push(await newTutorial(api, { status: 'published' }))
  return {
    during: publish,
    after: async () => {
      await publish()
      for (const { title } of made)
        await expect(() => expectSearch(page, title, title, true)).toPass(SOON)
    },
  }
}

/** A sensor's reading reaches a page that was open all along. */
const measuring: Task = async ({ admin, openAs }, tutorial) => {
  const page = await openAs()
  await openTutorial(page, tutorial)
  const value = block(page, 'value')
  await expect(value).toContainText('20.5')
  return {
    after: async () => {
      const sensor = await Sensor.connect()
      try {
        await expect(async () => {
          await sensor.sendUntilHeard(admin, tutorial.topic, '24.5')
          const again = value.getByRole('button', { name: 'Reconnect' })
          if (await again.isVisible()) await again.click()
          await expect(value).toContainText('24.5', { timeout: 2_000 })
        }).toPass(SOON)
      } finally {
        await sensor.close()
      }
    },
  }
}

const answering =
  (path: string): Task =>
  async () => ({
    after: async () => {
      const api = await Api.as()
      await expect(async () => void (await api.get(path))).toPass(SOON)
      await api.close()
    },
  })

const showingPictures: Task = async ({ openAs }, tutorial) => ({
  after: async () => {
    const page = await openAs()
    await expect(async () => {
      await openTutorial(page, tutorial)
      const picture = page.getByRole('img', { name: 'A resistor' })
      await picture.scrollIntoViewIfNeeded()
      expect(await picture.evaluate((i: HTMLImageElement) => i.naturalWidth)).toBeGreaterThan(0)
    }).toPass(SOON)
  },
})

/** Read a tutorial with a picture, a live value and a quiz. Returns how long the
 *  page kept its reader waiting, in milliseconds. */
async function read(page: Page, { slug, title }: Tutorial): Promise<number> {
  await page.goto(`/tutorial/${slug}`)
  const opened = Date.now()
  const heading = page.getByRole('heading', { level: 1, name: title })
  await expect(heading).toBeVisible({ timeout: 40_000 })
  const waited = Date.now() - opened
  await expect(page.getByText('Everything a reader needs.')).toBeVisible()
  await expect(block(page, 'value')).toContainText('Temperature now')
  await expect(page.getByRole('alert')).toHaveCount(0)
  return waited
}

/** And what a reader does there without an account. */
async function takeQuiz(page: Page): Promise<void> {
  const quiz = block(page, 'quiz')
  await quiz.scrollIntoViewIfNeeded()
  await quiz.getByRole('button', { name: 'The ohm' }).click()
  await quiz.getByRole('button', { name: 'Check answers' }).click()
  await expect(quiz).toContainText('Passed — 100%')
  await expect(page.getByText('Tutorial complete!')).toBeVisible()
}

/** Each part, what it does, and the finding if readers have to wait without it.
 *  MongoDB, tutorial-svc, Kong and nginx aren't here: reading is what they do. */
const PARTS: [
  part: string,
  tasks: Task[],
  options?: { tag?: string; fault?: string; patience?: number },
][] = [
  // The parts that TRD AVL-5 names, for every pull request.
  ['kafka', [notifying, searching]],
  ['mqtt-svc', [measuring]],
  ['notif-svc', [notifying]],
  ['search-svc', [searching]],
  ['asset-celery-worker', [converting(true)]],
  // The rest, on main.
  ['redis', [signingIn, notifying, converting(false)], { tag: '@main' }],
  // Every request takes two seconds more, and the theme isn't found (TPF-23). A
  // busy computer makes much more of that, so it has no sure limit to fail: take
  // `patience` away with the fault.
  ['redis-cache', [answering('/settings/theme'), measuring], { tag: '@main', patience: 40_000 }],
  [
    'auth-svc',
    [signingIn],
    { tag: '@main', fault: 'TPF-22: a newcomer, and whoever is signed in, waits for auth-svc' },
  ],
  ['user-svc', [signingIn], { tag: '@main' }],
  ['asset-svc', [showingPictures], { tag: '@main' }],
  ['settings-svc', [answering('/settings/theme')], { tag: '@main' }],
  ['shop-svc', [answering('/shop/products')], { tag: '@main' }],
  ['asset-celery-beat', [], { tag: '@main' }],
  ['mosquitto', [measuring], { tag: '@main' }],
]

// `npx playwright test` with nothing else runs every project, several at a time.
test.beforeEach(({}, { config }) =>
  test.skip(config.workers > 1, 'it needs the stack to itself: --workers=1'),
)

// Whatever a test did, the stack is whole again for the next one.
test.afterEach(() => startParts(...PARTS.map(([part]) => part)))

for (const [part, tasks, { tag, fault, patience = 10_000 } = {}] of PARTS)
  test(
    `TC-PLT-13 Readers go on reading without ${part}`,
    { tag: ['@faults', ...(tag ? [tag] : [])] },
    async ({ admin, newPerson, newTutorial, openAs }) => {
      const author = await newPerson('author')
      const student = await newPerson('student')
      const topic = `techlearn/test/${unique()}`
      const [, value] = livePage(await seedBroker(admin), topic)
      const tutorial = {
        topic,
        ...(await newTutorial(author.api, {
          name: 'Readable',
          status: 'published',
          blocks: [
            paragraph('text', 'Everything a reader needs.'),
            {
              id: 'picture',
              type: 'image',
              props: {
                asset_id: await author.api.upload(await freshFile('resistor.png')),
                alt: 'A resistor',
              },
            },
            value,
            {
              id: 'quiz',
              type: 'quiz',
              props: {
                title: 'Check yourself',
                questions: [
                  {
                    id: 'q1',
                    type: 'single',
                    question_text: 'What is the unit of resistance?',
                    options: [
                      { id: 'a', text: 'The volt', correct: false },
                      { id: 'b', text: 'The ohm', correct: true },
                    ],
                  },
                ],
              },
            },
          ],
        })),
      }
      if (tasks.includes(measuring)) {
        const sensor = await Sensor.connect()
        await sensor.sendUntilHeard(admin, topic, '20.5')
        await sensor.close()
      }
      const work = []
      for (const task of tasks)
        work.push(await task({ admin, newPerson, newTutorial, openAs }, tutorial))
      const learner = await openAs(student.session)
      const reading = async () => {
        // Someone new, whose browser has kept nothing, and a learner who comes back.
        const page = await openAs()
        const waited = [await read(page, tutorial)]
        await takeQuiz(page)
        waited.push(await read(learner, tutorial))
        return Math.max(...waited)
      }

      await reading()
      await stopPart(part)
      const waited = await reading()
      for (const { during } of work) await during?.()
      await startParts(part)
      await reading()
      for (const { after } of work) await after()
      // Nobody was signed out by it.
      await learner.goto('/')
      await expect(learner.getByRole('button', { name: 'Sign out' })).toBeVisible()
      if (fault) test.fail(true, fault)
      expect(waited, 'how long a reader waited while the part was down').toBeLessThan(patience)
    },
  )
