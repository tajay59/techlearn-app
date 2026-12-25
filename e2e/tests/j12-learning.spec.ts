// J-12: a learner's progress on every device, quizzes, polls, flashcards and
// procedures, and "My Learning". The cases are in docs/testing/cases/learning.md.
import { expectAccessible } from '../helpers/a11y.ts'
import { signIn, signInOnPage, type Person, type Session } from '../helpers/accounts.ts'
import type { Api } from '../helpers/api.ts'
import { Builder } from '../helpers/builder.ts'
import { block, openTutorial, progress, readTo } from '../helpers/reading.ts'
import { expect, test as base, type Page } from '../helpers/test.ts'
import { longPage, takeTo, type Block, type Tutorial } from '../helpers/tutorials.ts'
import type { Locator } from '@playwright/test'

const test = base.extend<{
  student: { person: Person; session: Session; api: Api }
  /** A published tutorial of an author who isn't in the test. */
  published: (blocks?: Block[], name?: string) => Promise<Tutorial>
}>({
  student: async ({ newPerson }, use) => use(await newPerson('student')),
  published: async ({ newPerson, newTutorial }, use) => {
    const { api } = await newPerson('author')
    await use((blocks = longPage(), name) =>
      newTutorial(api, { blocks, name, status: 'published' }),
    )
  },
})

const quiz = (settings = {}): Block => ({
  id: 'quiz',
  type: 'quiz',
  props: {
    title: 'Check yourself',
    pass_score: 70,
    show_answers: true,
    retry: true,
    questions: [
      ['What is the unit of resistance?', 'The volt', 'The ohm', 'Resistance is in ohms.'],
      ['What is the unit of current?', 'The watt', 'The ampere', 'Current is in amperes.'],
    ].map(([question_text, wrong, right, explanation], i) => ({
      id: `q${i}`,
      type: 'single',
      question_text,
      explanation,
      options: [
        { id: `q${i}-a`, text: wrong, correct: false },
        { id: `q${i}-b`, text: right, correct: true },
      ],
    })),
    ...settings,
  },
})

/** Pick these answers and have them checked. */
async function answer(within: Locator, ...answers: string[]): Promise<void> {
  await expect(within.getByRole('button', { name: 'Check answers' })).toBeDisabled()
  for (const text of answers) await within.getByRole('button', { name: text }).click()
  await within.getByRole('button', { name: 'Check answers' }).click()
}

/** Open "My Learning" as someone who has started something. */
async function openMyLearning(page: Page): Promise<void> {
  await page.goto('/profile')
  await expect(page.getByRole('heading', { level: 1, name: 'My Learning' })).toBeVisible()
}

/** The card of a tutorial in "My Learning". */
const card = (page: Page, { title }: Tutorial): Locator =>
  page
    .getByRole('link', { name: title, exact: true })
    .locator('xpath=ancestor::*[contains(., "% read")][1]')

/** The number above this word, at the top of "My Learning". */
const total = (page: Page, word: string): Locator =>
  page.getByText(word, { exact: true }).first().locator('xpath=preceding-sibling::*[1]')

test('TC-LRN-04 Progress follows a learner to another device @phone', async ({
  student,
  published,
  openAs,
}) => {
  const made = await published()
  const first = await openAs(student.session)
  const read = await readTo(first, made, 6)
  await first.getByRole('link', { name: 'All tutorials', exact: true }).click()
  await expect(first).toHaveURL('/learn')
  await expect
    .poll(async () => (await student.api.get(`/progress/${made.id}`)).read_percentage)
    .toBe(read)

  const second = await openAs(await signIn(student.person))
  await openTutorial(second, made)
  await expect(second.getByText(`Resuming at ${read}%`)).toBeAttached()
  await expect(progress(second)).toHaveAttribute('aria-valuenow', String(read))
  await expect(block(second, `part-${read / 10}`)).toBeInViewport()
})

test('TC-LRN-05 Reading done before signing in @phone', async ({ page, student, published }) => {
  const made = await published()
  const read = await readTo(page, made, 4)
  await page.goto('/login')
  await signInOnPage(page, student.person)
  await openTutorial(page, made)
  await expect(page.getByText(`Resuming at ${read}%`)).toBeAttached()
  await expect(block(page, `part-${read / 10}`)).toBeInViewport()
  await page.getByRole('link', { name: 'All tutorials', exact: true }).click()
  await expect.poll(async () => (await student.api.get('/progress')).data.length).toBe(1)
  await openMyLearning(page)
  await expect(card(page, made)).toContainText(`${read}% read`)
})

test('TC-LRN-06 Finishing a tutorial marks it complete @phone', async ({
  student,
  published,
  openAs,
}) => {
  const made = await published()
  const page = await openAs(student.session)
  await readTo(page, made, 10)
  await expect(progress(page)).toHaveAttribute('aria-valuenow', '100')
  await expect(page.getByText('Tutorial complete!')).toBeVisible()
  await expect(page.getByText('Completed', { exact: true })).toBeAttached()
  await expect
    .poll(async () => (await student.api.get(`/progress/${made.id}`)).completed)
    .toBe(true)
  await openMyLearning(page)
  await expect(card(page, made)).toContainText('Done')
  await expect(total(page, 'Completed')).toHaveText('1')
})

test('TC-LRN-07 Profile lists started and finished tutorials @phone', async ({
  student,
  admin,
  published,
  openAs,
}) => {
  const [a, b, c] = [
    await published(longPage(), 'Alpha'),
    await published(longPage(), 'Beta'),
    await published(longPage(), 'Gamma'),
  ]
  await admin.put(`/tutorials/${a.id}`, { metadata: { difficulty: 'intermediate' } })
  // Started in the order Alpha, Beta, Gamma, and Alpha looked at again last.
  for (const [{ id }, read_percentage, time_spent_seconds] of [
    [a, 20, 60],
    [b, 100, 180],
    [c, 60, 120],
    [a, 30, 120],
  ] as const)
    await student.api.put(`/progress/${id}`, {
      read_percentage,
      time_spent_seconds,
      last_block_id: `part-${read_percentage / 10}`,
    })

  const page = await openAs(student.session)
  await openMyLearning(page)
  await expect(total(page, 'Started')).toHaveText('3')
  await expect(total(page, 'Completed')).toHaveText('1')
  await expect(total(page, 'Time spent')).toHaveText('7m')
  await expect(card(page, a)).toContainText('30% read')
  await expect(card(page, a)).toContainText('intermediate')
  await expect(card(page, b)).toContainText('100% read')
  await expect(card(page, c)).toContainText('60% read')
  await expectAccessible(page, 'my learning')

  const sort = page.getByRole('combobox').filter({ hasText: 'Last accessed' })
  const titles = page.getByRole('link', { name: /^(Alpha|Beta|Gamma) / })
  for (const [order, tutorials] of [
    ['Last accessed', [a, c, b]],
    ['Progress', [b, c, a]],
    ['Started', [c, b, a]],
  ] as const) {
    await sort.selectOption(order)
    await expect(titles).toHaveText(tutorials.map(t => t.title))
  }

  await page.getByRole('link', { name: c.title }).click()
  await expect(page).toHaveURL(`/tutorial/${c.slug}`)
  await expect(page.getByText('Resuming at 60%')).toBeAttached()
  await expect(block(page, 'part-6')).toBeInViewport()
})

test('TC-LRN-08 A learner who hasn’t started anything @phone', async ({ student, openAs }) => {
  const page = await openAs(student.session)
  await page.goto('/profile')
  await expect(page.getByText('No tutorials started yet')).toBeVisible()
  await expect(total(page, 'Started')).toHaveText('0')
  await expect(total(page, 'Completed')).toHaveText('0')
  await expect(total(page, 'Time spent')).toHaveText('0s')
  await expect(page.getByRole('alert')).toHaveCount(0)
  await expectAccessible(page, 'my learning: empty')
  await page.getByRole('link', { name: 'Browse tutorials' }).click()
  await expect(page).toHaveURL('/')
})

test('TC-LRN-09 A started tutorial that is no longer published', async ({
  student,
  admin,
  published,
  openAs,
}) => {
  const made = await published()
  const kept = await published(longPage(), 'Still there')
  for (const { id } of [made, kept])
    await student.api.put(`/progress/${id}`, { read_percentage: 30, last_block_id: 'part-3' })
  await admin.post(`/tutorials/${made.id}/unpublish`)
  const page = await openAs(student.session)
  await openMyLearning(page)
  await expect(card(page, kept)).toContainText('30% read')
  await expect(page.getByText(made.title)).toHaveCount(0)
  await expect(page.locator(`a[href*="${made.slug}"]`)).toHaveCount(0)
})

test('TC-LRN-10 Answer a quiz and see the result @phone', async ({
  student,
  published,
  openAs,
}) => {
  const made = await published([quiz()])
  const page = await openAs(student.session)
  await openTutorial(page, made)
  const shown = block(page, 'quiz')
  await answer(shown, 'The volt', 'The ampere')
  await expect(shown).toContainText('Failed — 50% (pass mark: 70%)')
  await expect(shown).toContainText('Resistance is in ohms.')
  // The right answers look different from the wrong one, and from one not picked.
  const colour = (text: string) =>
    shown
      .getByRole('button', { name: text })
      .evaluate((e: HTMLElement) => getComputedStyle(e).backgroundColor)
  await expect(async () => {
    expect(await colour('The ohm')).toBe(await colour('The ampere'))
    expect(await colour('The volt')).not.toBe(await colour('The ohm'))
    expect(await colour('The volt')).not.toBe(await colour('The watt'))
  }).toPass({ timeout: 15_000 })
  await expectAccessible(page, 'quiz: result')
  const saved = async () => (await student.api.get(`/progress/${made.id}`)).quiz_results
  await expect.poll(saved).toMatchObject([{ score: 1, max_score: 2, passed: false }])
  await openMyLearning(page)
  await expect(card(page, made)).toContainText('0/1 quiz passed')
})

test('TC-LRN-10 A quiz that doesn’t mark the answers', async ({ page, published }) => {
  const made = await published([quiz({ show_answers: false, pass_score: undefined })])
  await openTutorial(page, made)
  const shown = block(page, 'quiz')
  await answer(shown, 'The volt', 'The ampere')
  await expect(shown).toContainText('Failed — 50% (pass mark: 70%)')
  await expect(shown.getByText('Resistance is in ohms.')).toHaveCount(0)
  await expect(async () => {
    const colours = await shown
      .getByRole('button', { name: /^(✓ ?)?The/ })
      .evaluateAll(all => all.map(e => getComputedStyle(e).backgroundColor))
    expect(colours[0], 'the wrong pick and the right one look alike').toBe(colours[3])
  }).toPass({ timeout: 15_000 }) // the colours fade in
})

test('TC-LRN-11 Try a quiz again', async ({ student, newPerson, published, openAs }) => {
  const made = await published([quiz()])
  const page = await openAs(student.session)
  await openTutorial(page, made)
  const shown = block(page, 'quiz')
  await answer(shown, 'The volt', 'The ampere')
  await shown.getByRole('button', { name: 'Try again' }).click()
  await expect(shown.getByRole('button', { pressed: true })).toHaveCount(0)
  await answer(shown, 'The ohm', 'The ampere')
  await expect(shown).toContainText('Passed — 100%')
  await expect
    .poll(async () => (await student.api.get(`/progress/${made.id}`)).quiz_results)
    .toMatchObject([{ score: 2, max_score: 2, passed: true }])
  const editing = await openAs((await newPerson('admin')).session)
  const builder = await Builder.open(editing, made.id)
  await builder.edit(builder.blocks.first())
  await builder.drawer
    .getByText('Allow retries', { exact: true })
    .locator('xpath=following::input[1]')
    .click()
  await builder.closeDrawer()
  await builder.bar.getByRole('button', { name: 'Push to live' }).click()
  await expect(editing.getByText('Changes pushed to live site')).toBeVisible()
  await openTutorial(page, made)
  await answer(shown, 'The ohm', 'The ampere')
  await expect(shown).toContainText('Passed — 100%')
  await expect(shown.getByRole('button', { name: /again|retry/i })).toHaveCount(0)
  await openMyLearning(page)
  await expect(card(page, made)).toContainText('1/1 quiz passed')
})

test('TC-LRN-12 A signed-out reader answers a quiz @phone', async ({
  page,
  student,
  published,
}) => {
  const made = await published([quiz()])
  const sent: string[] = []
  page.on('request', r => {
    if (r.method() !== 'GET' && !r.url().endsWith('/auth/refresh')) sent.push(r.url())
  })
  await openTutorial(page, made)
  const shown = block(page, 'quiz')
  await expect(shown).toContainText('Sign in to save your score.')
  await answer(shown, 'The volt', 'The ampere')
  await expect(shown).toContainText('Failed — 50% (pass mark: 70%)')
  await expect(shown).toContainText('Resistance is in ohms.')
  await expect(page.getByRole('alert')).toHaveCount(0)
  expect(sent, 'something reached the server').toEqual([])

  await page.reload()
  await shown.getByRole('link', { name: 'Sign in' }).click()
  await expect(page).toHaveURL(/\/login/)
  await signInOnPage(page, student.person)
  await expect(page).toHaveURL(`/tutorial/${made.slug}`)
  await expect(shown.getByRole('link', { name: 'Sign in' })).toHaveCount(0)
  await answer(shown, 'The ohm', 'The ampere')
  await expect(shown).toContainText('Passed — 100%')
  await expect
    .poll(async () => (await student.api.get(`/progress/${made.id}`)).quiz_results)
    .toMatchObject([{ score: 2, passed: true }])
})

const poll = (settings = {}): Block => ({
  id: 'poll',
  type: 'poll',
  props: {
    question: 'Which board?',
    options: ['Uno', 'Pico'],
    show_results_after: true,
    ...settings,
  },
})

test('TC-LRN-13 A signed-out reader sees “Log in to participate” on a poll', async ({
  page,
  student,
  published,
}) => {
  const made = await published([poll()])
  await openTutorial(page, made)
  const shown = block(page, 'poll')
  await expect(shown).toContainText('Which board?')
  await expect(shown.getByRole('listitem')).toHaveText(['Uno', 'Pico'])
  await expect(shown.getByRole('button')).toHaveCount(0)
  await shown.getByRole('link', { name: 'Log in to participate' }).click()
  await signInOnPage(page, student.person)
  await expect(page).toHaveURL(`/tutorial/${made.slug}`)
  await expect(shown.getByRole('button', { name: 'Uno' })).toBeEnabled()
})

test('TC-LRN-14 Vote in a poll and see how everyone voted', async ({
  page: visitor,
  student,
  newPerson,
  published,
  openAs,
}) => {
  test.slow() // the totals are counted again every 30 seconds
  // A poll for each setting of who sees the results.
  const polls = ['everyone', 'voters', 'nobody']
  const made = await published(
    polls.map(results_visibility => ({ ...poll({ results_visibility }), id: results_visibility })),
  )
  const half = /50%\s*\(1\)/
  const option = (page: Page, id: string, text: string) =>
    block(page, id).getByRole('listitem').filter({ hasText: text })

  const voters = [
    { page: await openAs(student.session), choice: 'Uno' },
    { page: await openAs((await newPerson('student')).session), choice: 'Pico' },
  ]
  for (const { page, choice } of voters) {
    await openTutorial(page, made)
    for (const id of polls) {
      const vote = block(page, id).getByRole('button', { name: 'Vote', exact: true })
      await expect(vote).toBeDisabled()
      await option(page, id, choice).getByRole('button').click()
      await vote.click()
      await expect(block(page, id)).toContainText('Thanks for voting.')
    }
  }
  for (const { page, choice } of voters) {
    await expect(async () => {
      await page.reload()
      for (const id of ['everyone', 'voters'])
        for (const text of ['Uno', 'Pico'])
          await expect(option(page, id, text)).toContainText(half, { timeout: 5_000 })
    }).toPass({ timeout: 60_000 })
    for (const id of polls) {
      await expect(option(page, id, choice)).toContainText('(your vote)')
      await expect(block(page, id).getByRole('button')).toHaveCount(0)
    }
    await expect(block(page, 'nobody')).not.toContainText('%')
  }

  await openTutorial(visitor, made)
  for (const text of ['Uno', 'Pico'])
    await expect(option(visitor, 'everyone', text)).toContainText(half)
  for (const id of ['voters', 'nobody']) {
    await expect(block(visitor, id)).toContainText('Log in to participate')
    await expect(block(visitor, id)).not.toContainText('%')
  }
})

test('TC-LRN-15 Procedure steps stay ticked @phone', async ({ student, published, openAs }) => {
  const steps = ['Place the resistor', 'Connect the LED', 'Switch it on', 'Measure']
  const made = await published([
    {
      id: 'steps',
      type: 'procedure',
      props: {
        title: 'Light the LED',
        steps: steps.map((title, i) => ({ id: `s${i}`, title, body: '' })),
        allow_check_off: true,
        show_progress: true,
        persist_progress: true,
      },
    },
  ])
  const page = await openAs(student.session)
  const step = (on: Page, n: number) =>
    on.getByRole('checkbox', { name: `Step ${n} done: ${steps[n - 1]}` })
  await openTutorial(page, made)
  for (const n of [1, 2]) {
    const kept = page.waitForResponse(
      r => r.url().includes('/procedure/') && r.request().method() === 'POST',
    )
    await step(page, n).click()
    expect((await kept).ok()).toBe(true)
  }
  await expect(page.getByText('2 / 4 steps complete')).toBeVisible()
  await expectAccessible(page, 'procedure')
  await page.reload()
  const elsewhere = await openAs(await signIn(student.person))
  await openTutorial(elsewhere, made)
  for (const where of [page, elsewhere])
    for (const n of [1, 2, 3, 4]) await expect(step(where, n)).toBeChecked({ checked: n <= 2 })
})

test('TC-LRN-16 Flashcard progress is kept', async ({
  student,
  admin,
  newPerson,
  newTutorial,
  openAs,
}) => {
  const author = await newPerson('author')
  const made = await newTutorial(author.api, { blocks: [] })
  const builder = await Builder.open(await openAs(author.session), made.id)
  await builder.edit(await builder.add('Interactive', 'Flashcard Deck'))
  const cards = [
    ['Volt', 'Potential'],
    ['Ampere', 'Current'],
    ['Ohm', 'Resistance'],
  ]
  for (const [front, back] of cards) {
    await builder.drawer.getByRole('button', { name: 'Add card' }).click()
    await builder.fill('What is...?', front)
    await builder.fill('The answer is...', back)
  }
  await builder.save()
  await takeTo(author.api, admin, made.id, 'published')

  const page = await openAs(student.session)
  await openTutorial(page, made)
  const mark = async (front: string, back: string, button: string) => {
    await expect(page.getByText(front, { exact: true })).toBeVisible()
    await page.getByRole('button', { name: 'Reveal answer' }).click()
    await expect(page.getByText(back, { exact: true })).toBeVisible()
    const kept = page.waitForResponse(
      r => r.url().includes('/flashcards/') && r.request().method() === 'POST',
    )
    await page.getByRole('button', { name: button }).click()
    expect((await kept).ok()).toBe(true)
  }
  await mark('Volt', 'Potential', 'Got it')
  await mark('Ampere', 'Current', 'Still learning')
  await expect(page.getByText('1 / 3 known')).toBeVisible()

  await page.reload()
  const elsewhere = await openAs(await signIn(student.person))
  await openTutorial(elsewhere, made)
  for (const where of [page, elsewhere]) {
    await expect(where.getByText('1 / 3 known')).toBeVisible()
    // Each card that has been marked says so.
    const states = new Set<string>()
    await expect(async () => {
      for (const [front] of cards)
        if (await where.getByText(front, { exact: true }).isVisible())
          for (const state of ['✓ Known', '↺ Still learning'])
            if (await where.getByText(state).isVisible()) states.add(`${front} ${state}`)
      if (states.size < 2)
        await where
          .getByRole('button', { name: 'Reveal answer' })
          .locator('xpath=following::button[1]')
          .click()
      expect(states).toEqual(new Set(['Volt ✓ Known', 'Ampere ↺ Still learning']))
    }).toPass({ timeout: 15_000 })
  }

  // Know them all, start over, and that is kept too.
  const done = page.getByText('All done!')
  const press = async (button: string, method: string) => {
    const kept = page.waitForResponse(
      r => r.url().includes('/flashcards/') && r.request().method() === method,
    )
    await page.getByRole('button', { name: button }).click()
    expect((await kept).ok()).toBe(true)
  }
  for (let n = 0; n < 2 * cards.length && !(await done.isVisible()); n++) {
    await page.getByRole('button', { name: 'Reveal answer' }).click()
    await press('Got it', 'POST')
  }
  await expect(done).toBeVisible()
  await press('Start over', 'PUT')
  for (const where of [page, elsewhere]) {
    await where.reload()
    await expect(where.getByText('0 / 3 known')).toBeVisible()
  }
})
