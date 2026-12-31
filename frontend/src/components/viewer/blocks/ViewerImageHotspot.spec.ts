import { mount } from '@vue/test-utils'
import { afterEach, beforeEach, expect, it } from 'vitest'
import type { AnyBlock } from '@/types/tutorial'
import ViewerImageHotspot from './ViewerImageHotspot.vue'

const block = {
  id: 'b',
  type: 'image_hotspot',
  props: {
    asset_id: 'a1',
    pins: [
      { id: 'p1', x: 2, y: 10, label: 'Reset', description: 'Starts it again' },
      { id: 'p2', x: 98, y: 90, label: '', description: 'Power' },
    ],
  },
} as unknown as AnyBlock

let wrapper: ReturnType<typeof mount>
const pin = (n: number) => wrapper.findAll('button')[n]
const isOpen = (n: number) => pin(n).attributes('aria-expanded') === 'true'

beforeEach(() => {
  wrapper = mount(ViewerImageHotspot, {
    props: { block },
    attachTo: document.body,
    global: { stubs: { AppIcon: true } },
  })
})
afterEach(() => wrapper.unmount())

it('has the number that it shows in its name', async () => {
  const props = { ...block.props, pin_style: 'numbered' }
  await wrapper.setProps({ block: { ...block, props } as unknown as AnyBlock })
  expect(pin(0).text()).toBe('1')
  expect(pin(0).attributes('aria-label')).toBe('1. Reset')
})

it('names each pin, and opens its card with a tap or a click', async () => {
  expect(pin(0).attributes('aria-label')).toBe('Reset')
  expect(pin(1).attributes('aria-label')).toBe('Point 2')
  expect(wrapper.text()).not.toContain('Starts it again')

  await pin(0).trigger('click', { detail: 1 })
  expect(isOpen(0)).toBe(true)
  const card = wrapper.get(`#${pin(0).attributes('aria-controls')}`)
  expect(card.text()).toContain('Starts it again')

  await pin(1).trigger('click', { detail: 1 })
  expect([isOpen(0), isOpen(1)]).toEqual([false, true])
  await pin(1).trigger('click', { detail: 1 })
  expect(isOpen(1)).toBe(false)
})

it('opens and closes with Enter', async () => {
  await pin(0).trigger('click', { detail: 0 })
  expect(isOpen(0)).toBe(true)
  await pin(0).trigger('click', { detail: 0 })
  expect(isOpen(0)).toBe(false)
})

it('shows the card under the pointer, and closes with Escape or a click elsewhere', async () => {
  await wrapper.findAll('[data-hotspot]')[0].trigger('mouseenter')
  expect(isOpen(0)).toBe(true)
  document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
  await wrapper.vm.$nextTick()
  expect(isOpen(0)).toBe(false)

  await pin(0).trigger('click', { detail: 1 })
  document.body.dispatchEvent(new Event('pointerdown', { bubbles: true }))
  await wrapper.vm.$nextTick()
  expect(isOpen(0)).toBe(false)
})
