// Flashcards and procedure steps are kept on the reader's account (PRD LRN-7).
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import type { Component } from 'vue'
import type { AnyBlock } from '@/types/tutorial'

const { get, post, put } = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn(), put: vi.fn() }))
vi.mock('@/composables/useApi', () => ({ default: { get, post, put } }))
vi.mock('@/stores/auth', () => ({ useAuthStore: () => ({ isAuthenticated: true }) }))
vi.mock('vuetify', () => ({ useTheme: () => ({ current: { value: { colors: {} } } }) }))

const { default: ViewerFlashcardDeck } = await import('./ViewerFlashcardDeck.vue')
const { default: ViewerProcedure } = await import('./ViewerProcedure.vue')

const slot = { template: '<div><slot name="icon" /><slot /></div>' }
const stubs = {
  AppIcon: true,
  VProgressLinear: true,
  VChip: slot,
  VAlert: slot,
  VTimeline: slot,
  VTimelineItem: slot,
  VCard: slot,
  VCardText: slot,
  VBtn: { template: '<button><slot /></button>' },
  VCheckbox: { template: '<input type="checkbox" class="tick" />' },
}
const NOTE = "Your last change wasn't saved."

async function open(component: Component, type: string, props: Record<string, unknown>) {
  const block = { id: 'b1', type, props } as unknown as AnyBlock
  const page = mount(component, { props: { block, tutorialId: 't1' }, global: { stubs } })
  await flushPromises()
  const press = async (label: string) => {
    await page
      .findAll('button')
      .find(b => b.text().includes(label))!
      .trigger('click')
    await flushPromises()
  }
  return { page, press }
}

beforeEach(() => {
  for (const call of [get, post, put]) call.mockReset().mockResolvedValue({ data: {} })
})

describe('a flashcard deck', () => {
  const URL = '/progress/t1/flashcards/b1/progress'
  const cards = ['c1', 'c2'].map(id => ({ id, front: `Front ${id}`, back: `Back ${id}` }))
  const deck = () => open(ViewerFlashcardDeck, 'flashcard_deck', { cards })

  it('shows what was saved, without cards that the author removed', async () => {
    get.mockResolvedValue({ data: { known: ['c1', 'gone'], learning: ['c2'] } })
    const { page } = await deck()
    expect(get).toHaveBeenCalledWith(URL)
    expect(page.text()).toContain('1 / 2 known')
    expect(page.text()).not.toContain('All done!')
  })

  it('saves each card, and says so when one was not saved', async () => {
    const { page, press } = await deck()
    await press('Reveal answer')
    post.mockRejectedValue(new Error())
    await press('Got it')
    expect(post).toHaveBeenCalledWith(URL, { card_id: 'c1', known: true })
    expect(page.text()).toContain(NOTE)
    await press('Reveal answer')
    post.mockResolvedValue({ data: {} })
    await press('Still learning')
    expect(post).toHaveBeenLastCalledWith(URL, { card_id: 'c2', known: false })
    expect(page.text()).not.toContain(NOTE)
  })

  it.each(['Start over', 'Review again'])('%s is saved too', async label => {
    get.mockResolvedValue({ data: { known: ['c1', 'c2'], learning: [] } })
    const { page, press } = await deck()
    await press(label)
    expect(put).toHaveBeenCalledWith(URL, { known: [], learning: [] })
    expect(page.text()).toContain('0 / 2 known')
  })
})

describe('a procedure', () => {
  const URL = '/progress/t1/procedure/b1/progress'
  const steps = ['s1', 's2'].map(id => ({ id, title: `Step ${id}`, body: '' }))

  it('shows the steps that were ticked, without removed ones', async () => {
    get.mockResolvedValue({ data: { checked: ['s1', 'gone'] } })
    const { page } = await open(ViewerProcedure, 'procedure', { steps })
    expect(get).toHaveBeenCalledWith(URL)
    expect(page.text()).toContain('1 / 2 steps complete')
  })
})
