import { createPinia, setActivePinia } from 'pinia'
import { flushPromises, shallowMount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { openQuestion } from '@/composables/useConfirm'
import { useAuthStore } from '@/stores/auth'
import { useBuilderStore } from '@/stores/builder'
import { useFontPairingStore } from '@/stores/fontPairing'
import { useTutorialStore } from '@/stores/tutorial'
import BuilderPage from './[[tutorialId]].vue'

const ID = '0123456789abcdef01234567'
const toast = vi.hoisted(() => vi.fn())

vi.mock('vue-router', async original => ({
  ...(await original<object>()),
  useRoute: () => ({ path: `/builder/${ID}`, params: { tutorialId: ID }, query: {} }),
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}))
vi.mock('@/composables/useToast', () => ({ useToast: () => ({ add: toast }) }))
vi.mock('@/utils/tutorialFonts', async original => ({
  ...(await original<object>()),
  loadAllFonts: vi.fn(),
}))

let page: VueWrapper
const calls: string[] = []

beforeEach(async () => {
  setActivePinia(createPinia())
  calls.length = 0
  toast.mockClear()
  vi.spyOn(useFontPairingStore(), 'fetchPairs').mockResolvedValue(undefined as never)
  const tutorials = useTutorialStore()
  vi.spyOn(tutorials, 'fetchOne').mockImplementation(async () => {
    tutorials.current = { id: ID, status: 'draft', title: 'Ohm' } as never
    return undefined as never
  })
  vi.spyOn(tutorials, 'transition').mockImplementation(async (_, action) => {
    calls.push(action)
    return 'in_review'
  })
  const builder = useBuilderStore()
  vi.spyOn(builder, 'loadTutorial').mockImplementation(async id => {
    builder.tutorialId = id
  })
  vi.spyOn(builder, 'acquireLock').mockResolvedValue(true)
  vi.spyOn(builder, 'releaseLock').mockResolvedValue(undefined as never)
  vi.spyOn(builder, 'saveManual').mockImplementation(async () => {
    calls.push('save')
    return 'v2'
  })
  const auth = useAuthStore()
  vi.spyOn(auth, 'hasRole').mockReturnValue(true)
  page = shallowMount(BuilderPage, {
    global: {
      renderStubDefaultSlot: true,
      stubs: {
        AppIcon: true,
        VBtn: { template: '<button><slot /></button>' },
        VLayout: { template: '<div><slot /></div>' },
        VMain: { template: '<div><slot /></div>' },
      },
    },
  })
  await flushPromises()
})
afterEach(() => page.unmount())

async function submit() {
  const button = page.findAll('button').find(b => b.text().includes('Submit for Review'))
  await button!.trigger('click')
  await flushPromises()
}

it('submitting saves what is on screen first', async () => {
  useBuilderStore().isDirty = true
  await submit()
  expect(calls).toEqual(['save', 'submit'])
})

it('submitting a saved page makes no second version', async () => {
  await submit()
  expect(calls).toEqual(['submit'])
})

it('nothing is submitted when the save is refused, and the reason is shown', async () => {
  const builder = useBuilderStore()
  builder.isDirty = true
  vi.mocked(builder.saveManual).mockRejectedValueOnce({
    response: {
      status: 422,
      data: { type: 'https://example.org/problems/x', detail: 'The link is not allowed.' },
    },
  })
  await submit()
  expect(calls).toEqual([])
  expect(toast).toHaveBeenCalledWith(
    expect.objectContaining({ summary: 'Not submitted', detail: 'The link is not allowed.' }),
  )
})

it('a newer version is replaced only if the author says so', async () => {
  const builder = useBuilderStore()
  const refusal = {
    response: { data: { type: 'https://example.org/problems/edited-meanwhile', detail: 'Newer' } },
  }
  const refuse = async () => {
    builder.newerVersion = {
      id: 'v5',
      number: 5,
      savedAt: '2026-12-27T18:02:00Z',
      savedBy: 'editor',
    }
    throw refusal
  }
  builder.isDirty = true
  for (const yes of [false, true]) {
    vi.mocked(builder.saveManual).mockClear().mockImplementationOnce(refuse)
    await submit()
    expect(openQuestion.value?.message).toContain('someone else saved version 5 on 27 Dec')
    expect(calls).toEqual([])
    openQuestion.value!.answer(yes)
    await flushPromises()
    expect(vi.mocked(builder.saveManual).mock.calls).toEqual(yes ? [[], [undefined, true]] : [[]])
  }
  expect(calls).toEqual(['save', 'submit'])
})

it('leaving on a slow connection does not empty the tutorial opened next', async () => {
  const builder = useBuilderStore()
  let answer!: () => void
  vi.mocked(builder.releaseLock).mockReturnValueOnce(new Promise<void>(done => (answer = done)))
  page.unmount()
  expect(builder.tutorialId).toBeNull() // left at once
  builder.tutorialId = 'the next one'
  answer()
  await flushPromises()
  expect(builder.tutorialId).toBe('the next one')
})

it('says that changes are unsaved, for how long, and that a save failed', async () => {
  vi.useFakeTimers({ now: Date.now() })
  page.unmount()
  const builder = useBuilderStore()
  builder.$patch({ isDirty: true, syncedAt: null, localSavedAt: Date.now() })
  page = shallowMount(BuilderPage, {
    global: { stubs: { AppIcon: true, VLayout: { template: '<div><slot /></div>' } } },
  })
  await vi.advanceTimersByTimeAsync(100)
  builder.$patch({ isDirty: true, syncedAt: null, localSavedAt: Date.now() })
  await flushPromises()
  expect(page.text()).toMatch(/Unsaved\s+· kept on this device just now/)
  await vi.advanceTimersByTimeAsync(20 * 60_000)
  expect(page.text()).toContain('kept on this device 20m ago')
  builder.saveFailed = true
  await flushPromises()
  expect(page.text()).toContain('Save failed: try again')
  vi.useRealTimers()
})
