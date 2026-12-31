import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { expect, it, vi } from 'vitest'
import api from '@/composables/useApi'
import { useBuilderStore } from '@/stores/builder'
import BuilderRecoveryModal from './BuilderRecoveryModal.vue'

it('says that the server has a newer version than the local copy', async () => {
  setActivePinia(createPinia())
  const builder = useBuilderStore()
  builder.tutorialId = '6b286584829f5dcccca615fe'
  const copy = {
    tutorialId: builder.tutorialId,
    pageTree: { schema_version: '1.8', layout: [] },
    undoStack: [],
    redoStack: [],
    savedAt: Date.parse('2026-12-20T10:00:00Z'),
    syncedAt: null,
  }
  const get = vi.spyOn(api, 'get').mockResolvedValue({
    data: {
      data: [
        { id: 'v9', version_number: 9, created_at: '2026-12-27T18:02:00Z', created_by: 'editor' },
      ],
    },
  })
  const modal = mount(BuilderRecoveryModal, {
    global: {
      stubs: {
        VDialog: { template: '<div><slot /></div>' },
        VCard: { template: '<div><slot /></div>' },
      },
    },
  })
  for (const [baseVersionId, newer] of [
    ['v8', true],
    ['v9', false],
    [undefined, true], // a copy from before the base was kept: by its time
  ] as const) {
    builder.newerVersion = null
    builder.pendingRecovery = null
    await flushPromises()
    builder.pendingRecovery = { ...copy, baseVersionId }
    await flushPromises()
    expect(modal.find('[role=status]').exists(), String(baseVersionId)).toBe(newer)
  }
  expect(modal.get('[role=status]').text()).toContain('someone else saved version 9 on 27 Dec')
  get.mockRestore()
})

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
