import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'
import type { AnyBlock } from '@/types/tutorial'

vi.mock('@/composables/useThemeColour', () => ({ useThemeColour: () => (c: unknown) => c }))
vi.mock('@/components/viewer/ViewerBlock.vue', () => ({
  default: defineComponent({
    props: ['block'],
    setup: props => () => h('p', { class: 'nested' }, props.block.props.text),
  }),
}))

const { default: ViewerTabs } = await import('./ViewerTabs.vue')
const { default: ViewerAccordion } = await import('./ViewerAccordion.vue')
const { default: NestedBlock } = await import('@/components/builder/blocks/parts/NestedBlock.vue')

const slot = { template: '<div><slot /></div>' }
const stubs = {
  AppIcon: true,
  ...Object.fromEntries(
    ['Tabs', 'Tab', 'TabsWindow', 'TabsWindowItem', 'ExpansionPanels', 'ExpansionPanel']
      .concat('ExpansionPanelTitle', 'ExpansionPanelText')
      .map(name => [`V${name}`, slot]),
  ),
}

const child = (id: string, visible?: boolean) => ({
  id,
  type: 'paragraph',
  visible,
  props: { text: id },
})
const children = [child('shown', true), child('hidden', false), child('old')]
const place = { id: 'x', label: 'One', title: 'One', blockIds: ['shown', 'hidden', 'old'] }

beforeEach(() => setActivePinia(createPinia()))

it.each([
  ['tabs', ViewerTabs, { tabs: [place] }],
  ['accordion', ViewerAccordion, { items: [place] }],
] as const)('leaves a hidden block out of %s', (type, component, props) => {
  const block = { id: 'b', type, props, children } as unknown as AnyBlock
  const wrapper = mount(component as never, {
    props: { block, tutorialId: 't' } as never,
    global: { stubs },
  })
  expect(wrapper.findAll('.nested').map(n => n.text())).toEqual(['shown', 'old'])
})

it('keeps a hidden block in the builder, marked, and out of the preview', async () => {
  const wrapper = mount(NestedBlock, {
    props: { child: children[1] as unknown as AnyBlock, preview: false },
    global: { stubs },
  })
  expect(wrapper.text()).toContain('Hidden from readers')
  await wrapper.setProps({ preview: true })
  expect(wrapper.find('.nested').exists()).toBe(false)
})
