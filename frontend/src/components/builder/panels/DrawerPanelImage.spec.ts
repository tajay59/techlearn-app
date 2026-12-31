import { mount } from '@vue/test-utils'
import { beforeEach, expect, it, vi } from 'vitest'
import type { AnyBlock } from '@/types/tutorial'

const saved: [string, unknown][] = []
vi.mock('@/stores/builder', () => ({
  useBuilderStore: () => ({
    updateProp: (_id: string, key: string, value: unknown) => saved.push([key, value]),
  }),
}))

const { default: DrawerPanelImage } = await import('./DrawerPanelImage.vue')

const picker = { name: 'AssetPickerDialog', emits: ['select'], template: '<div />' }
const slot = { template: '<div><slot /></div>' }
beforeEach(() => void (saved.length = 0))

function pick(props: object, id: string, alt: string) {
  const panel = mount(DrawerPanelImage, {
    props: { block: { id: 'b', type: 'image', props } as unknown as AnyBlock },
    shallow: true,
    global: {
      stubs: {
        AssetPickerDialog: picker,
        VSheet: slot,
        VTabsWindow: slot,
        VTabsWindowItem: slot,
      },
    },
  })
  panel.getComponent(picker).vm.$emit('select', id, alt)
  return saved.filter(([key]) => key === 'alt').map(([, value]) => value)
}

it.each([
  ['a picture without words gets the library’s', {}, 'new', 'A board', ['A board']],
  [
    'another picture gets its own',
    { asset_id: 'old', alt: 'A pump' },
    'new',
    'A board',
    ['A board'],
  ],
  ['the same picture keeps the author’s', { asset_id: 'old', alt: 'Mine' }, 'old', 'A board', []],
  ['words aren’t cleared', { asset_id: 'old', alt: 'Mine' }, 'new', '', []],
])('%s', (_what, props, id, alt, expected) => {
  expect(pick(props, id, alt)).toEqual(expected)
})
