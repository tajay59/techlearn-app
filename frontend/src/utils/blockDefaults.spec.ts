import { mount } from '@vue/test-utils'
import { expect, it } from 'vitest'
import AddBlockMenu from '@/components/builder/blocks/parts/AddBlockMenu.vue'
import { blockDefaults } from './blockDefaults'

const slots = { template: '<div><slot name="activator" :props="{}" /><slot /></div>' }

it('gives every block of the menu inside tabs and accordions something to start with', async () => {
  const menu = mount(AddBlockMenu, {
    props: { modelValue: true },
    global: { stubs: { VMenu: slots, VCard: slots, AppIcon: true } },
  })
  for (const button of menu.findAll('.grid button')) await button.trigger('click')
  const types = menu.emitted<[string]>('add')!.map(([type]) => type)
  expect(types).toContain('video')
  expect(types.filter(type => !Object.keys(blockDefaults(type)).length)).toEqual([])
  expect(blockDefaults('video')).toMatchObject({ source_type: 'external', controls: true })
})

it('gives each block of tabs its own IDs', () => {
  const ids = [blockDefaults('tabs'), blockDefaults('tabs')].flatMap(p =>
    (p.tabs as { id: string }[]).map(t => t.id),
  )
  expect(new Set(ids).size).toBe(4)
})

it('has nothing for a type it does not know', () => {
  expect(blockDefaults('unheard_of')).toEqual({})
})
