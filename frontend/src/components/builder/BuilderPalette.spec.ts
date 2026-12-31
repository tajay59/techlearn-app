import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { defineComponent, ref } from 'vue'
import { expect, it, vi } from 'vitest'
import { useBuilderStore } from '@/stores/builder'
import { useBuilderUIStore } from '@/stores/builderUI'
import BuilderPalette from './BuilderPalette.vue'

const mobile = ref(false)
vi.mock('vuetify', () => ({ useDisplay: () => ({ mobile }) }))

// The block contract (Test Strategy section 4.3), the frontend's half: a page
// with one block of every type the palette offers, added the way the builder
// adds them, is written to tests/contracts/palette-page-tree.json. The other
// half, in services/tutorial-svc/tests/test_block_contract.py, checks that
// tutorial-svc accepts that file. When a block type or its default props
// change, this fails until the file is updated:
//
//   npm run test -- -u BuilderPalette
//
const CONTRACT = '../../../../tests/contracts/palette-page-tree.json'

const slots = defineComponent({
  template: '<div><slot /></div>',
})

it('writes the page tree of every block type in the palette', async () => {
  setActivePinia(createPinia())
  // The same ids on every run, so the file changes only when the palette does.
  let n = 0
  vi.spyOn(Math, 'random').mockImplementation(() => ((n += 1) * 0.0137) % 1)
  let block = 0
  vi.spyOn(crypto, 'randomUUID').mockImplementation(
    () => `00000000-0000-4000-8000-${String(++block).padStart(12, '0')}`,
  )

  const palette = mount(BuilderPalette, {
    global: { stubs: { VNavigationDrawer: slots, AppIcon: true } },
  })
  for (const button of palette.findAll('li button')) await button.trigger('click')

  const store = useBuilderStore()
  for (const [type, props] of palette.emitted<[string, Record<string, unknown>]>('add-block') ??
    []) {
    store.addBlock(type, props)
  }
  const types = store.pageTree.layout.map(b => b.type)
  expect(types.length).toBeGreaterThanOrEqual(30)
  expect(new Set(types).size).toBe(types.length)
  await expect(JSON.stringify(store.pageTree, null, 2) + '\n').toMatchFileSnapshot(CONTRACT)
})

it('shuts after a block is added only where it lies over the page', async () => {
  setActivePinia(createPinia())
  const ui = useBuilderUIStore()
  const palette = mount(BuilderPalette, {
    global: { stubs: { AppIcon: true, VNavigationDrawer: slots } },
  })
  const add = () => palette.get('li button').trigger('click')
  await add()
  expect(ui.componentDrawer).toBe(true)
  mobile.value = true
  await add()
  expect(ui.componentDrawer).toBe(false)
  expect(palette.emitted('add-block')).toHaveLength(2)
})
