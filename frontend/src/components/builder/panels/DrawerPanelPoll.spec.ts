import { beforeEach, describe, expect, it, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import type { AnyBlock } from '@/types/tutorial'
import type { PollProps } from '@/types/blocks'

const saved: Record<string, any> = {}
vi.mock('@/stores/builder', () => ({
  useBuilderStore: () => ({
    updateProp: (_id: string, key: string, value: unknown) => {
      saved[key] = value
    },
  }),
}))

const { default: DrawerPanelPoll } = await import('./DrawerPanelPoll.vue')

const slot = { template: '<div><slot /></div>' }
const field = {
  props: ['modelValue', 'placeholder'],
  emits: ['update:modelValue'],
  template: `<input class="field" :value="modelValue" :placeholder="placeholder"
    @input="$emit('update:modelValue', $event.target.value)" />`,
}
const stubs = {
  AppIcon: true,
  PanelContainerStyle: true,
  VSwitch: true,
  VDivider: true,
  VSheet: slot,
  VTabs: slot,
  VTab: slot,
  VTabsWindow: slot,
  VTabsWindowItem: slot,
  VExpansionPanels: slot,
  VExpansionPanel: slot,
  VExpansionPanelTitle: slot,
  VExpansionPanelText: slot,
  VTextarea: field,
  VTextField: field,
  VSelect: { name: 'VSelect', props: ['modelValue', 'items', 'label'], template: '<div />' },
}

function open(props: PollProps) {
  const block = { id: 'b1', type: 'poll', props } as unknown as AnyBlock
  return mount(DrawerPanelPoll, { props: { block }, global: { stubs } })
}
const press = (panel: ReturnType<typeof open>, label: string, nth = 0) =>
  panel.findAll(`button[aria-label="${label}"]`)[nth].trigger('click')

beforeEach(() => {
  for (const key of Object.keys(saved)) delete saved[key]
})

describe('the settings of a poll', () => {
  const poll = { options: ['ESP32', 'Pi', 'Uno'] } as PollProps

  it('keeps the ID of every option that is reworded, moved or left', async () => {
    const panel = open(poll)
    await panel.find('input[placeholder="Option 1"]').setValue('ESP32-S3')
    expect(saved.options).toEqual(['ESP32-S3', 'Pi', 'Uno'])
    await press(panel, 'Move down')
    await press(panel, 'Remove option', 2)
    expect(saved.options).toEqual(['Pi', 'ESP32-S3'])
    expect(saved.choices).toEqual([
      { id: 'o2', text: 'Pi' },
      { id: 'o1', text: 'ESP32-S3' },
    ])
  })

  it('gives a new option an ID that no removed one had', async () => {
    const panel = open(poll)
    await press(panel, 'Remove option', 2)
    await panel.find('input[placeholder="New option…"]').setValue('  Uno ')
    await panel
      .findAll('button')
      .find(b => b.text() === 'Add')!
      .trigger('click')
    expect(saved.options).toEqual(['ESP32', 'Pi', 'Uno'])
    expect(['o1', 'o2', 'o3']).not.toContain(saved.choices[2].id)
  })

  it.each([
    ['everyone', true],
    ['voters', true],
    ['nobody', false],
  ])('shows the results to %s, in the older form too', async (who, after) => {
    const select = open({ ...poll, show_results_after: false } as PollProps).findComponent({
      name: 'VSelect',
    })
    expect(select.props('modelValue')).toBe('nobody')
    select.vm.$emit('update:modelValue', who)
    expect(saved).toEqual({ results_visibility: who, show_results_after: after })
  })
})
