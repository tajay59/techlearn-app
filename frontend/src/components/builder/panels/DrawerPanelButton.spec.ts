import { mount } from '@vue/test-utils'
import { beforeEach, expect, it, vi } from 'vitest'
import type { AnyBlock } from '@/types/tutorial'

const block = (id: string, type: string, props: object = {}, visible = true) =>
  ({ id, type, props, visible }) as unknown as AnyBlock

const layout = [
  block('h', 'heading', { text: 'Wire it up' }),
  block('q', 'quiz'),
  block('secret', 'paragraph', { text: 'Draft' }, false),
  block('b', 'button'),
]
const saved: [string, unknown][] = []
vi.mock('@/stores/builder', () => ({
  useBuilderStore: () => ({
    pageTree: { layout },
    updateProp: (_id: string, key: string, value: unknown) => saved.push([key, value]),
  }),
}))

const { default: DrawerPanelButton } = await import('./DrawerPanelButton.vue')

const slot = { template: '<div><slot /></div>' }
const picker = { name: 'AssetPickerDialog', emits: ['select'], template: '<div />' }
const select = { name: 'VSelect', props: ['modelValue', 'items'], template: '<div />' }

function open(props: object) {
  return mount(DrawerPanelButton, {
    props: { block: block('b', 'button', props) },
    global: {
      stubs: {
        AppIcon: true,
        PanelContainerStyle: true,
        AssetPickerDialog: picker,
        VSelect: select,
        VTextField: true,
        VSwitch: true,
        VDivider: true,
        ...Object.fromEntries(
          ['Sheet', 'Tabs', 'Tab', 'TabsWindow', 'TabsWindowItem', 'ExpansionPanels']
            .concat('ExpansionPanel', 'ExpansionPanelTitle', 'ExpansionPanelText')
            .map(name => [`V${name}`, slot]),
        ),
      },
    },
  })
}
const press = (panel: ReturnType<typeof open>, text: string) =>
  panel
    .findAll('button')
    .find(b => b.text() === text)!
    .trigger('click')

beforeEach(() => (saved.length = 0))

it('offers the other blocks readers see, by their words', () => {
  const list = open({ action_type: 'scroll', url: 'h' }).findComponent(select)
  expect(list.props()).toEqual({
    modelValue: 'h',
    items: [
      { value: 'h', title: 'Wire it up (heading)' },
      { value: 'q', title: 'Quiz' },
    ],
  })
})

it('says so when the block it led to is gone', () => {
  expect(open({ action_type: 'scroll', url: 'x' }).get('[role="alert"]').text()).toContain(
    'no longer on the page',
  )
})

it('takes a file from the library', async () => {
  const panel = open({ action_type: 'download' })
  panel.findComponent(picker).vm.$emit('select', 'a1')
  expect(saved).toEqual([['url', '/media/a1?variant=original']])
})

it('drops an address that the new action cannot use', async () => {
  await press(open({ action_type: 'url', url: 'https://example.org' }), 'Scroll')
  expect(saved).toEqual([
    ['url', ''],
    ['action_type', 'scroll'],
  ])
  saved.length = 0
  await press(open({ action_type: 'url', url: 'https://example.org/a.zip' }), 'Download')
  expect(saved).toEqual([['action_type', 'download']])
})
