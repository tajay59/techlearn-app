import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { defineComponent, type Component } from 'vue'
import { beforeEach, describe, expect, it } from 'vitest'
import DrawerPanelMqttGauge from './DrawerPanelMqttGauge.vue'
import DrawerPanelMqttValue from './DrawerPanelMqttValue.vue'

// The settings say how many decimals readers get. The number has had three
// names, and ViewerBlock.vue reads them in the same order.
const slots = defineComponent({ template: '<div><slot /></div>' })
const box = defineComponent({
  props: ['modelValue'],
  template: '<input :value="modelValue" />',
})

function decimalsShown(panel: Component, props: Record<string, unknown>): string {
  const names = ['VSheet', 'VTabs', 'VTab', 'VTabsWindow', 'VTabsWindowItem', 'VExpansionPanels']
  names.push('VExpansionPanel', 'VExpansionPanelTitle', 'VExpansionPanelText', 'VBtn', 'VSwitch')
  const wrapper = mount(panel, {
    props: { block: { id: 'b1', type: 'mqtt_value', props } } as never,
    global: {
      stubs: {
        ...Object.fromEntries(names.map(name => [name, slots])),
        VTextField: box,
        VDivider: true,
        AppIcon: true,
        PanelContainerStyle: true,
      },
    },
  })
  const caption = wrapper
    .findAll('div')
    .find(d => d.text() === 'Decimal places' && !d.find('*').exists())!
  return caption.element.parentElement!.querySelector('input')!.value
}

describe.each([
  ['value', DrawerPanelMqttValue],
  ['gauge', DrawerPanelMqttGauge],
])('the decimal places in the settings of an MQTT %s', (_, panel) => {
  beforeEach(() => setActivePinia(createPinia()))

  it.each([
    ['a block straight from the palette', { decimal_places: 2 }, '2'],
    ['a block of an older page', { decimals: 3 }, '3'],
    ['a block whose number was set here', { decimalPlaces: 0, decimal_places: 2 }, '0'],
    ['a block without one', {}, '1'],
  ])('%s', (_name, props, shown) => {
    expect(decimalsShown(panel, props)).toBe(shown)
  })
})
