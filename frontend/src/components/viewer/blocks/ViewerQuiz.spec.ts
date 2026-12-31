import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { useAuthStore } from '@/stores/auth'
import type { AnyBlock } from '@/types/tutorial'

const post = vi.hoisted(() => vi.fn(() => Promise.resolve()))
vi.mock('@/composables/useApi', () => ({ default: { post } }))
vi.mock('vue-router', () => ({
  useRouter: () => ({ currentRoute: { value: { fullPath: '/tutorial/x' } } }),
}))

const { default: ViewerQuiz } = await import('./ViewerQuiz.vue')

const option = (text: string, correct = false) => ({ id: text, text, correct })
const single = {
  id: 'q1',
  question_text: 'Which is a metal?',
  type: 'single',
  options: [option('Copper', true), option('Glass')],
}
const multiple = {
  id: 'q2',
  question_text: 'Which conduct?',
  type: 'multiple',
  options: [option('Silver', true), option('Rubber'), option('Gold', true)],
}

function quiz(questions: unknown[], more: Record<string, unknown> = {}) {
  const wrapper = mount(ViewerQuiz, {
    props: {
      block: { id: 'b', type: 'quiz', props: { questions, ...more } } as unknown as AnyBlock,
      tutorialId: 't',
    },
    global: { stubs: { AppIcon: true, RouterLink: true } },
  })
  const button = (text: string) => wrapper.findAll('button').find(b => b.text().includes(text))!
  return {
    wrapper,
    button,
    pick: (...texts: string[]) =>
      texts.reduce((done, t) => done.then(() => button(t).trigger('click')), Promise.resolve()),
    check: () => button('Check answers').trigger('click'),
  }
}

beforeEach(() => {
  setActivePinia(createPinia())
  post.mockClear()
})

describe('a question with several right answers', () => {
  it.each([
    [['Silver', 'Gold'], 100],
    [['Silver'], 0],
    [['Silver', 'Rubber', 'Gold'], 0],
  ])('%j gives %i%%', async (answers, score) => {
    const q = quiz([multiple])
    expect(q.wrapper.text()).toContain('Choose all that apply')
    await q.pick(...answers)
    await q.check()
    expect(q.wrapper.text()).toContain(`${score}%`)
  })

  it('lets an answer be taken back, and needs at least one', async () => {
    const q = quiz([multiple])
    await q.pick('Rubber')
    expect(q.button('Rubber').attributes('aria-pressed')).toBe('true')
    await q.pick('Rubber')
    expect(q.button('Rubber').attributes('aria-pressed')).toBe('false')
    expect(q.button('Check answers').attributes('disabled')).toBeDefined()
  })
})

describe('a question with one right answer', () => {
  it('keeps the last answer chosen', async () => {
    const q = quiz([single])
    expect(q.wrapper.text()).not.toContain('Choose all that apply')
    await q.pick('Copper', 'Glass')
    expect(q.button('Copper').attributes('aria-pressed')).toBe('false')
    await q.check()
    expect(q.wrapper.text()).toContain('0%')
  })
})

it("saves a signed-in learner's score", async () => {
  vi.spyOn(useAuthStore(), 'isAuthenticated', 'get').mockReturnValue(true)
  const q = quiz([single, multiple], { pass_score: 50 })
  await q.pick('Copper', 'Silver')
  await q.check()
  await flushPromises()
  expect(post).toHaveBeenCalledWith('/progress/t/quiz', {
    quiz_block_id: 'b',
    score: 1,
    max_score: 2,
    passed: true,
  })
  expect(q.wrapper.text()).toContain('Passed')
})

it('asks the questions in another order when the author wants that, and scores them the same', async () => {
  const random = vi.spyOn(Math, 'random').mockReturnValue(0)
  const q = quiz([single, multiple], { randomise: true })
  const asked = q.wrapper.findAll('[role="group"]').map(g => g.text())
  expect(asked[0]).toContain('1. Which conduct?')
  expect(asked[1]).toContain('2. Which is a metal?')
  await q.pick('Copper', 'Silver', 'Gold')
  await q.check()
  expect(q.wrapper.text()).toContain('100%')
  random.mockRestore()
})
