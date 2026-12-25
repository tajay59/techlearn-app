import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { expect, it, vi } from 'vitest'
import { useBuilderStore } from '@/stores/builder'
import BuilderRecoveryModal from './BuilderRecoveryModal.vue'

it('says when the saved version did not load, and lets the author choose again', async () => {
  setActivePinia(createPinia())
  const builder = useBuilderStore()
  builder.pendingRecovery = {
    tutorialId: '6b286584829f5dcccca615fe',
    pageTree: { schema_version: '1.8', layout: [] },
    undoStack: [],
    redoStack: [],
    savedAt: Date.now(),
    syncedAt: null,
  }
  const load = vi.spyOn(builder, 'discardIDBAndLoad').mockRejectedValueOnce(new Error('offline'))
  const modal = mount(BuilderRecoveryModal, {
    global: {
      stubs: {
        VDialog: { template: '<div><slot /></div>' },
        VCard: { template: '<div><slot /></div>' },
      },
    },
  })
  const discard = () => modal.findAll('button').find(b => b.text().startsWith('Discard'))
  expect(modal.find('[role=alert]').exists()).toBe(false)

  await discard()?.trigger('click')
  await flushPromises()
  expect(modal.get('[role=alert]').text()).toContain("The saved version didn't load.")

  load.mockResolvedValueOnce()
  await discard()?.trigger('click')
  await flushPromises()
  expect(load).toHaveBeenCalledTimes(2)
  expect(modal.find('[role=alert]').exists()).toBe(false)
})
