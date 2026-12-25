import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, expect, it, vi } from 'vitest'
import api from '@/composables/useApi'
import AssetPickerDialog from './AssetPickerDialog.vue'

const asset = (n: number) => ({
  id: `6b286584829f5dcccca615f${n}`,
  original_name: `picture-${n}.png`,
  asset_type: 'image',
  size_bytes: 2048,
  uploaded_at: '2026-12-01T10:00:00Z',
})
const answer = (next_cursor: string | null) => ({
  data: { data: [asset(1), asset(2)], meta: { total: 3, next_cursor } },
})

const pass = { template: '<div><slot /></div>' }
async function open(props = {}) {
  const dialog = mount(AssetPickerDialog, {
    props: { modelValue: false, ...props },
    attachTo: document.body,
    global: { stubs: { VDialog: pass, VCard: pass } },
  })
  await dialog.setProps({ modelValue: true })
  await flushPromises()
  return dialog
}

beforeEach(() => {
  vi.restoreAllMocks()
  document.body.innerHTML = ''
  setActivePinia(createPinia())
})

it('keeps to the wanted purpose when it loads more', async () => {
  const get = vi.spyOn(api, 'get').mockResolvedValue(answer('next'))
  const dialog = await open({ purpose: 'product' })
  await dialog
    .findAll('button')
    .find(b => b.text().startsWith('Load more'))!
    .trigger('click')
  await flushPromises()
  const lists = get.mock.calls.filter(([path]) => path === '/assets')
  expect(lists).toHaveLength(2)
  expect(lists[1][1]?.params).toMatchObject({ cursor: 'next', purpose: 'product' })
})

it('leaves the arrow keys to the search field', async () => {
  vi.spyOn(api, 'get').mockResolvedValue(answer(null))
  const dialog = await open()
  const key = new KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true, cancelable: true })
  dialog.get('input[type=search]').element.dispatchEvent(key)
  expect(key.defaultPrevented).toBe(false)
})

it('says when the library did not load, and tries again', async () => {
  const get = vi.spyOn(api, 'get').mockRejectedValue(new Error('offline'))
  const dialog = await open()
  expect(dialog.get('[role=alert]').text()).toContain('Could not load the library')
  expect(dialog.text()).not.toContain('Nothing here yet')

  get.mockResolvedValue(answer(null))
  await dialog.get('[role=alert] button').trigger('click')
  await flushPromises()
  expect(dialog.find('[role=alert]').exists()).toBe(false)
  expect(dialog.text()).toContain('picture-1.png')
})
