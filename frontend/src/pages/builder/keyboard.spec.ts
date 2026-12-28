import { createPinia, setActivePinia } from 'pinia'
import { flushPromises, shallowMount } from '@vue/test-utils'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import BuilderBlock from '@/components/builder/BuilderBlock.vue'
import BuilderPalette from '@/components/builder/BuilderPalette.vue'
import { useBuilderStore } from '@/stores/builder'
import { useBuilderUIStore } from '@/stores/builderUI'
import { useFontPairingStore } from '@/stores/fontPairing'
import { useTutorialStore } from '@/stores/tutorial'
import BuilderPage from './[[tutorialId]].vue'

const ID = '0123456789abcdef01234567'

vi.mock('vue-router', async original => ({
  ...(await original<object>()),
  useRoute: () => ({ path: `/builder/${ID}`, params: { tutorialId: ID }, query: {} }),
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}))
vi.mock('@/utils/tutorialFonts', async original => ({
  ...(await original<object>()),
  loadAllFonts: vi.fn(),
}))

const scrolled: string[] = []
let page: ReturnType<typeof shallowMount>

/** The builder with these paragraphs on the page. */
async function open(...texts: string[]) {
  const builder = useBuilderStore()
  vi.spyOn(builder, 'loadTutorial').mockImplementation(async id => {
    builder.tutorialId = id
  })
  vi.spyOn(builder, 'releaseLock').mockResolvedValue(undefined as never)
  vi.spyOn(builder, 'acquireLock').mockResolvedValue(true)
  const slot = { template: '<div><slot /></div>' }
  page = shallowMount(BuilderPage, {
    attachTo: document.body,
    global: {
      stubs: { AppIcon: true, VBtn: true, VLayout: slot, VMain: slot, BuilderBlock: false },
    },
  })
  await flushPromises()
  for (const text of texts) builder.addBlock('paragraph', { text })
  await flushPromises()
  return builder
}
const words = () => useBuilderStore().pageTree.layout.map(b => (b.props as { text: string }).text)
const said = () => page.get('p[aria-live]').text()
const button = (text: string, name: string) =>
  page
    .findAllComponents(BuilderBlock)
    .find(b => (b.props('block').props as { text: string }).text === text)!
    .get<HTMLButtonElement>(`button[aria-label="${name} ${text}`.concat('"]'))

beforeEach(() => {
  setActivePinia(createPinia())
  scrolled.length = 0
  vi.stubGlobal('fetch', async () => new Response(null, { status: 204 }))
  vi.stubGlobal('matchMedia', () => ({ matches: true }))
  vi.stubGlobal('requestAnimationFrame', (then: () => void) => then())
  Element.prototype.scrollIntoView = function (this: HTMLElement) {
    scrolled.push(this.dataset.blockId!)
  }
  vi.spyOn(useFontPairingStore(), 'fetchPairs').mockResolvedValue(undefined as never)
  vi.spyOn(useTutorialStore(), 'fetchOne').mockResolvedValue(undefined as never)
})
afterEach(() => {
  page.unmount()
  vi.unstubAllGlobals()
})

it('moves a block with Alt and an arrow, says so, and keeps the focus on it', async () => {
  await open('One', 'Two', 'Three')
  const edit = button('Two', 'Edit')
  edit.element.focus()
  await edit.trigger('keydown', { key: 'ArrowDown', altKey: true })
  await flushPromises()
  expect(words()).toEqual(['One', 'Three', 'Two'])
  expect(said()).toBe('Paragraph “Two” moved to 3 of 3')
  // Down is disabled at the bottom
  expect(document.activeElement?.getAttribute('title')).toBe('Move up (Alt+Up)')
  await edit.trigger('keydown', { key: 'ArrowDown', altKey: true })
  expect(words()).toEqual(['One', 'Three', 'Two'])
})

it('adds a block after the selected one, in view and selected', async () => {
  const builder = await open('One', 'Two')
  const ui = useBuilderUIStore()
  ui.selectBlock(builder.pageTree.layout[0].id)
  page.getComponent(BuilderPalette).vm.$emit('add-block', 'paragraph', { text: 'New' })
  await flushPromises()
  expect(words()).toEqual(['One', 'New', 'Two'])
  expect(builder.pageTree.layout.map(b => b.display_order)).toEqual([0, 1, 2])
  expect(ui.selectedId).toBe(builder.pageTree.layout[1].id)
  expect(scrolled).toEqual([ui.selectedId])
  expect(said()).toBe('Paragraph added, 2 of 3')
  builder.undo()
  expect(words()).toEqual(['One', 'Two'])
})

it('goes on from the next block after one is removed', async () => {
  await open('One', 'Two', 'Three')
  await button('Two', 'Remove').trigger('click')
  await flushPromises()
  expect(words()).toEqual(['One', 'Three'])
  expect(document.activeElement).toBe(button('Three', 'Edit').element)
  expect(said()).toContain('Block removed')
  await button('Three', 'Remove').trigger('click')
  await flushPromises()
  expect(document.activeElement).toBe(button('One', 'Edit').element)
})

it('puts a copy after the block, selects it and goes on from there', async () => {
  const builder = await open('One', 'Two')
  await button('One', 'Duplicate').trigger('click')
  await flushPromises()
  expect(words()).toEqual(['One', 'One', 'Two'])
  const [first, copy] = builder.pageTree.layout
  expect(useBuilderUIStore().selectedId).toBe(copy.id)
  expect(document.activeElement?.closest('[data-block-id]')?.getAttribute('data-block-id')).toBe(
    copy.id,
  )
  expect(said()).toBe('Paragraph “One” duplicated, the copy is 2 of 3')
  // They no longer have anything in common
  builder.updateProp(copy.id, 'text', 'Changed')
  expect((first.props as { text: string }).text).toBe('One')
})

it('copies a block inside a tab into the same tab', async () => {
  const builder = await open()
  const tab = { id: 'a', label: 'A', blockIds: [] }
  const tabs = builder.addBlock('tabs', { tabs: [tab, { ...tab, id: 'b' }] })
  const child = builder.addChildBlock(tabs, 'a', 'paragraph', { text: 'In A' })
  builder.addChildBlock(tabs, 'a', 'paragraph', { text: 'Last' })
  const copy = builder.duplicateBlock(child)
  await flushPromises()
  const props = builder.pageTree.layout[0].props as { tabs: { blockIds: string[] }[] }
  expect(props.tabs.map(t => t.blockIds.length)).toEqual([3, 0])
  expect(props.tabs[0].blockIds.slice(0, 2)).toEqual([child, copy])
  expect(said()).toBe('Paragraph “In A” duplicated')
  builder.undo()
  expect(builder.pageTree.layout[0].children).toHaveLength(2)
})
