import { flushPromises, shallowMount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import api from '@/composables/useApi'
import { openQuestion } from '@/composables/useConfirm'
import { toastQueue } from '@/composables/useToast'
import { useBuilderStore } from '@/stores/builder'
import BuilderVersionPanel from './BuilderVersionPanel.vue'

const ID = '0123456789abcdef01234567'
const OLD = { id: 'v3', version_number: 3, type: 'manual', created_at: '2026-12-01T00:00:00Z' }

let page: VueWrapper
let builder: ReturnType<typeof useBuilderStore>
let calls: string[]
let answers: () => Promise<unknown>

beforeEach(async () => {
  setActivePinia(createPinia())
  builder = useBuilderStore()
  calls = []
  answers = async () => ({ data: { schema_version: '1.8', layout: [] } })
  vi.spyOn(api, 'get').mockImplementation(((url: string) =>
    url.endsWith('/page-tree')
      ? answers()
      : Promise.resolve({ data: { data: [OLD], meta: { total: 1 } } })) as never)
  for (const how of ['put', 'post'] as const)
    vi.spyOn(api, how).mockImplementation((async (url: string, body: any) => {
      calls.push(`${how} ${url.split('/').pop()} ${body?._label ?? ''}`.trim())
      return { data: { version_id: 'v4' } }
    }) as never)
  await builder.loadTutorial(ID)
  page = shallowMount(BuilderVersionPanel, { props: { tutorialId: ID } })
  await flushPromises()
})
afterEach(() => {
  page.unmount()
  builder.reset()
  vi.restoreAllMocks()
})

const button = () =>
  page.findAll('button').find(b => /restore/i.test(b.text() + b.attributes('title')))

async function restore(answer?: boolean) {
  await button()!.trigger('click')
  if (answer !== undefined) openQuestion.value!.answer(answer)
  await vi.waitFor(async () => {
    await flushPromises()
    expect(button()!.attributes('disabled')).toBeUndefined()
  })
}

it('restores at once when everything is saved', async () => {
  await restore()
  expect(openQuestion.value).toBeNull()
  expect(calls).toEqual(['post restore'])
  expect(toastQueue.value[toastQueue.value.length - 1]?.summary).toBe('Restored to v3')
})

it('asks about unsaved changes, and saves them as a version first', async () => {
  builder.addBlock('paragraph')
  await restore(false)
  expect(calls).toEqual([])
  await restore(true)
  expect(calls).toEqual(['put page-tree Before restoring v3', 'post restore'])
  expect(builder.pendingRecovery).toBeNull()
})

it('says that it was restored when only loading it failed, and saves nothing over it', async () => {
  answers = () => Promise.reject(new Error('offline'))
  await restore()
  expect(page.text()).toContain('Restored to v3, but it couldn’t be loaded')
  builder.addBlock('paragraph')
  await builder.saveManual()
  expect(vi.mocked(api.put).mock.lastCall![1]).toMatchObject({ _base_version_id: 'unknown' })
})
