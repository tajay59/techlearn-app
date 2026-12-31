import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { expect, it, vi } from 'vitest'
import api from '@/composables/useApi'
import BuilderVersionPanel from './BuilderVersionPanel.vue'

it('tells versions that did not load from a tutorial without versions', async () => {
  setActivePinia(createPinia())
  const get = vi.spyOn(api, 'get').mockRejectedValueOnce(new Error('offline'))
  const panel = mount(BuilderVersionPanel, {
    props: { tutorialId: '6b286584829f5dcccca615fe' },
    global: { stubs: { VDialog: true } },
  })
  await flushPromises()
  expect(panel.get('[role=alert]').text()).toBe('Could not load versions')
  expect(panel.text()).not.toContain('No versions yet')

  get.mockResolvedValue({ data: { data: [], meta: { pages: 1 } } })
  await panel
    .findAll('button')
    .find(b => b.text().includes('Refresh'))!
    .trigger('click')
  await flushPromises()
  expect(panel.find('[role=alert]').exists()).toBe(false)
  expect(panel.text()).toContain('No versions yet')
})
