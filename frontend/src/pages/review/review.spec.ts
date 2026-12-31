import { createPinia, setActivePinia } from 'pinia'
import { flushPromises, shallowMount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import api from '@/composables/useApi'
import { openQuestion } from '@/composables/useConfirm'
import { useAuthStore } from '@/stores/auth'
import ReviewPage from './[id].vue'

const ID = '0123456789abcdef01234567'
vi.mock('vue-router', async original => ({
  ...(await original<object>()),
  useRoute: () => ({ params: { id: ID }, query: {} }),
}))

let page: VueWrapper
let version: (answer: object) => void
let status = 'in_review'

// With the real box around the blocks
const open = () => shallowMount(ReviewPage, { global: { stubs: { PageBlocks: false } } })

beforeEach(async () => {
  setActivePinia(createPinia())
  useAuthStore().$patch({ user: { role: 'admin' } } as never)
  vi.spyOn(api, 'post').mockResolvedValue({ data: {} })
  vi.spyOn(api, 'get').mockImplementation(((url: string) =>
    url.includes('/versions/')
      ? new Promise(done => (version = done))
      : Promise.resolve({
          data: {
            id: ID,
            title: 'Ohm',
            status,
            workflow: { review_version_id: 'v', approved_version_id: 'v' },
          },
        })) as never)
  page = open()
  await flushPromises()
})
afterEach(() => page.unmount())

const button = (text: string) => page.findAll('button').find(b => b.text().includes(text))!

async function loaded() {
  version({ data: { version_number: 4, page_tree: { layout: [] } } })
  await flushPromises()
}

it('nothing can be approved before it is on the screen', async () => {
  expect(button('Approve').attributes('disabled')).toBeDefined()
  await loaded()
  expect(button('Approve').attributes('disabled')).toBeUndefined()
})

it('approving asks first, and names the version', async () => {
  await loaded()
  await button('Approve').trigger('click')
  expect(openQuestion.value?.title).toBe('Approve version 4?')
  openQuestion.value!.answer(false)
  await flushPromises()
  expect(api.post).not.toHaveBeenCalled()

  await button('Approve').trigger('click')
  openQuestion.value!.answer(true)
  await flushPromises()
  expect(api.post).toHaveBeenCalledWith(`/tutorials/${ID}/approve`)
})

it('what the author wrote is drawn in its own box', async () => {
  await loaded()
  expect(page.find('main').classes()).toContain('page-content')
})

it('an approved one can still be sent back', async () => {
  page.unmount()
  status = 'approved'
  page = open()
  await flushPromises()
  await loaded()
  await button('Request changes').trigger('click')
  await flushPromises()
  expect(api.post).toHaveBeenCalledWith(`/tutorials/${ID}/request-changes`)
  status = 'in_review'
})
