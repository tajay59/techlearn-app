import { beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import type { AnyBlock } from '@/types/tutorial'

const { get, post, auth } = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
  auth: { isAuthenticated: true },
}))
vi.mock('@/composables/useApi', () => ({ default: { get, post } }))
vi.mock('@/stores/auth', () => ({ useAuthStore: () => auth }))
vi.mock('vue-router', () => ({
  useRouter: () => ({ currentRoute: { value: { fullPath: '/tutorial/ohms-law' } } }),
}))

const { default: ViewerPoll } = await import('./ViewerPoll.vue')

const stubs = {
  AppIcon: true,
  VBtn: { template: '<button class="vote"><slot /></button>' },
  RouterLink: { props: ['to'], template: '<a :data-to="JSON.stringify(to)"><slot /></a>' },
}
const URL = '/tutorials/t1/polls/b1'
const NOT_VOTED = { my_vote: null, results: null }

const results = (voters: number, ...votes: number[]) => ({
  voters,
  options: votes.map((n, i) => ({ option_id: `o${i + 1}`, votes: n })),
})
const refusal = (status: number) => Object.assign(new Error(), { response: { status } })

async function open(props: Record<string, unknown> = {}, tutorialId = 't1') {
  const block = {
    id: 'b1',
    type: 'poll',
    props: { question: 'Which board?', options: ['ESP32', 'Pi'], ...props },
  } as unknown as AnyBlock
  const poll = mount(ViewerPoll, { props: { block, tutorialId }, global: { stubs } })
  await flushPromises()
  return {
    poll,
    options: () => poll.findAll('.poll-option'),
    vote: async () => {
      await poll.get('.vote').trigger('click')
      await flushPromises()
    },
  }
}

beforeEach(() => {
  auth.isAuthenticated = true
  get.mockReset().mockResolvedValue({ data: NOT_VOTED })
  post.mockReset()
})

describe('a poll', () => {
  it('sends the vote and shows how everyone voted', async () => {
    post.mockResolvedValue({ data: { my_vote: ['o2'], results: results(4, 1, 3) } })
    const { poll, options, vote } = await open()
    expect(get).toHaveBeenCalledWith(URL)
    expect(poll.get('.vote').attributes('disabled')).toBeDefined()

    await options()[0].trigger('click')
    await options()[1].trigger('click') // one choice only: this replaces it
    expect(options().map(o => o.attributes('aria-pressed'))).toEqual(['false', 'true'])
    await vote()

    expect(post).toHaveBeenCalledWith(`${URL}/votes`, { option_ids: ['o2'] })
    expect(options()[0].text()).toContain('25%')
    expect(options()[1].text()).toContain('75%')
    expect(options()[1].text()).toContain('(your vote)')
    expect(poll.text()).toContain('4 people have voted.')
    expect(poll.find('.vote').exists()).toBe(false) // the first vote is final
    expect(poll.text()).not.toContain('Vote again')
  })

  it('takes several choices when the author allows it', async () => {
    post.mockResolvedValue({ data: { my_vote: ['o1', 'o2'], results: null } })
    const { options, vote } = await open({ multiple: true })
    for (const i of [0, 1, 0, 0]) await options()[i].trigger('click')
    await vote()
    expect([...post.mock.calls[0][1].option_ids].sort()).toEqual(['o1', 'o2'])
  })

  it('shows an earlier vote, and only thanks when the results stay hidden', async () => {
    get.mockResolvedValue({ data: { my_vote: ['o1'], results: null } })
    const { poll, options } = await open()
    expect(options()[0].text()).toContain('(your vote)')
    expect(poll.text()).toContain('Thanks for voting.')
    expect(poll.text()).not.toContain('%')
  })

  it('says that the option voted for is gone', async () => {
    get.mockResolvedValue({ data: { my_vote: [], results: results(0, 0, 0) } })
    const { poll } = await open()
    expect(poll.text()).toContain('no longer in this poll')
    expect(poll.text()).toContain('Nobody has voted yet.')
  })

  it('asks a signed-out reader to log in, and shows results meant for everyone', async () => {
    auth.isAuthenticated = false
    get.mockResolvedValue({ data: { my_vote: null, results: results(1, 1, 0) } })
    const { poll, options } = await open()
    expect(poll.get('a').text()).toBe('Log in to participate')
    expect(poll.get('a').attributes('data-to')).toContain('/tutorial/ohms-law')
    await options()[0].trigger('click')
    expect(poll.find('.vote').exists()).toBe(false)
    expect(poll.text()).toContain('1 person has voted.')
  })

  it('keeps the choice when the vote was not saved', async () => {
    post.mockRejectedValue(refusal(500))
    const { poll, options, vote } = await open()
    await options()[0].trigger('click')
    await vote()
    expect(poll.text()).toContain("Your vote wasn't saved. Try again.")
    expect(options()[0].attributes('aria-pressed')).toBe('true')
  })

  it('shows the vote that was cast in another tab', async () => {
    post.mockRejectedValue(refusal(409))
    const { options, vote } = await open()
    await options()[0].trigger('click')
    get.mockResolvedValue({ data: { my_vote: ['o2'], results: null } })
    await vote()
    expect(options()[1].text()).toContain('(your vote)')
  })

  it('can be loaded again after a failure', async () => {
    get.mockRejectedValue(refusal(503))
    const { poll } = await open()
    expect(poll.text()).toContain("The poll couldn't be loaded.")
    get.mockResolvedValue({ data: NOT_VOTED })
    await poll.get('p button').trigger('click')
    await flushPromises()
    expect(poll.find('.vote').exists()).toBe(true)
  })

  it('stores nothing in the builder or in a draft', async () => {
    const builder = await open({}, '')
    expect(get).not.toHaveBeenCalled()
    get.mockRejectedValue(refusal(404))
    for (const { poll } of [builder, await open()]) {
      expect(poll.find('.vote').exists()).toBe(false)
      expect(poll.text()).toContain('Readers can vote once the tutorial is published.')
    }
  })
})
