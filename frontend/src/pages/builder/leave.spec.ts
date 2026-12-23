import { createPinia, setActivePinia } from 'pinia'
import { flushPromises, shallowMount } from '@vue/test-utils'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { useAuthStore } from '@/stores/auth'
import { useBuilderStore } from '@/stores/builder'
import { useFontPairingStore } from '@/stores/fontPairing'
import { useTutorialStore } from '@/stores/tutorial'
import BuilderPage from './[[tutorialId]].vue'

const ID = '0123456789abcdef01234567'

vi.mock('vue-router', async original => ({
  ...(await original<object>()),
  useRoute: () => ({ path: `/builder/${ID}`, params: { tutorialId: ID }, query: {} }),
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}))
vi.mock('primevue/usetoast', () => ({ useToast: () => ({ add: vi.fn() }) }))
vi.mock('@/utils/tutorialFonts', async original => ({
  ...(await original<object>()),
  loadAllFonts: vi.fn(),
}))

const sent = vi.fn(async () => new Response(null, { status: 204 }))

beforeEach(() => {
  setActivePinia(createPinia())
  sent.mockClear()
  vi.stubGlobal('fetch', sent)
  vi.spyOn(useFontPairingStore(), 'fetchPairs').mockResolvedValue(undefined as never)
  vi.spyOn(useTutorialStore(), 'fetchOne').mockResolvedValue(undefined as never)
  const builder = useBuilderStore()
  vi.spyOn(builder, 'loadTutorial').mockImplementation(async id => {
    builder.tutorialId = id
  })
  vi.spyOn(builder, 'releaseLock').mockResolvedValue(undefined as never)
  useAuthStore().accessToken = 'token'
})
afterEach(() => vi.unstubAllGlobals())

/** Open the builder, and close the tab as Safari does: it sends pagehide only. */
async function closeTheTab(gotTheLock: boolean) {
  vi.spyOn(useBuilderStore(), 'acquireLock').mockResolvedValue(gotTheLock)
  const page = shallowMount(BuilderPage, {
    global: { stubs: { AppIcon: true, VBtn: true, VLayout: true, VMain: true } },
  })
  await flushPromises()
  window.dispatchEvent(new Event('pagehide'))
  page.unmount()
}

it('closing the tab gives the lock back', async () => {
  await closeTheTab(true)
  expect(sent).toHaveBeenCalledExactlyOnceWith(
    `/api/v1/tutorials/${ID}/lock/release`,
    expect.objectContaining({ method: 'DELETE', keepalive: true }),
  )
})

it('closing a tab that never had the lock sends nothing', async () => {
  await closeTheTab(false)
  expect(sent).not.toHaveBeenCalled()
})
