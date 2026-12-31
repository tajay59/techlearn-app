import { beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'

const get = vi.hoisted(() => vi.fn())
vi.mock('@/composables/useApi', () => ({ default: { get } }))
vi.mock('vue-router', () => ({
  useRouter: () => ({ push: vi.fn() }),
  useRoute: () => ({ path: '/profile' }),
}))
vi.mock('@/stores/auth', () => ({ useAuthStore: () => ({ isAuthenticated: true }) }))

const { default: Profile } = await import('./profile.vue')

const slot = { template: '<div><slot /><slot name="append" /></div>' }
const stubs = {
  AppIcon: true,
  SiteNav: true,
  TwoStepSettings: true,
  VDialog: true,
  VAlert: slot,
  VBtn: { template: '<button><slot /></button>' },
  RouterLink: { props: ['to'], template: '<a :href="to"><slot /></a>' },
}

const record = (n: number, more = {}) => ({
  id: `p${n}`,
  tutorial_id: `t${n}`,
  read_percentage: 33.333,
  completed: false,
  started_at: '2026-12-20T10:00:00+00:00',
  last_accessed: '2026-12-21T10:00:00+00:00',
  time_spent_seconds: 60,
  quiz_results: [],
  tutorial: { slug: `slug-${n}`, title: `Tutorial ${n}`, category: 'IoT', difficulty: 'beginner' },
  ...more,
})

const answer = (data: unknown[], page = 1, pages = 1) => ({
  data: { data, meta: { total: 2, page, per_page: 100, pages } },
})

async function open() {
  const page = mount(Profile, { global: { stubs } })
  await flushPromises()
  return page
}

beforeEach(() => {
  setActivePinia(createPinia())
  get.mockReset()
})

describe('My Learning', () => {
  it('lists every started tutorial, from all pages, with a link to each', async () => {
    get.mockResolvedValueOnce(answer([record(1)], 1, 2))
    get.mockResolvedValueOnce(answer([record(2, { completed: true })], 2, 2))
    const page = await open()
    expect(get.mock.calls.map(([path]) => path)).toEqual(['/progress', '/progress'])
    expect(page.text()).toContain('2 tutorials')
    expect(page.find('a[href="/tutorial/slug-1"]').text()).toBe('Tutorial 1')
    expect(page.find('a[href="/tutorial/slug-2"]').text()).toBe('Tutorial 2')
    expect(page.text()).toContain('33% read')
    expect(page.text()).not.toContain('No tutorials started yet')
  })

  it('shows one that is no longer published without a link', async () => {
    get.mockResolvedValueOnce(answer([record(1, { tutorial: null })]))
    const page = await open()
    expect(page.text()).toContain('Tutorial unavailable')
    expect(page.find('a[href^="/tutorial/"]').exists()).toBe(false)
  })

  it('says so when nothing was started', async () => {
    get.mockResolvedValueOnce(answer([]))
    expect((await open()).text()).toContain('No tutorials started yet')
  })

  it('says that loading failed, rather than that nothing was started, and tries again', async () => {
    get.mockRejectedValueOnce(new Error('offline'))
    const page = await open()
    expect(page.text()).toContain('couldn’t be loaded')
    expect(page.text()).not.toContain('No tutorials started yet')
    get.mockResolvedValueOnce(answer([record(1)]))
    await page
      .findAll('button')
      .find(b => b.text() === 'Try again')!
      .trigger('click')
    await flushPromises()
    expect(page.text()).toContain('Tutorial 1')
  })
})
