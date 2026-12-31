import { mount } from '@vue/test-utils'
import { defineComponent, ref } from 'vue'
import { afterEach, expect, it } from 'vitest'
import { moved } from '@/utils/moved'
import MoveButtons from './MoveButtons.vue'

const List = defineComponent({
  components: { MoveButtons },
  setup() {
    const items = ref(['a', 'b', 'c'])
    const move = (i: number, by: -1 | 1) => (items.value = moved(items.value, i, by))
    return { items, move }
  },
  template: `<ul><li v-for="(x, i) in items" :key="x" :id="x">
    <MoveButtons :index="i" :count="items.length" @move="by => move(i, by)" /></li></ul>`,
})

afterEach(() => (document.body.innerHTML = ''))

it('moves an item, keeps the focus with it and says where it is', async () => {
  const list = mount(List, { attachTo: document.body, global: { stubs: { AppIcon: true } } })
  const order = () => list.findAll('li').map(li => li.element.id)
  const focus = () => {
    const button = document.activeElement as HTMLElement
    return [button.closest('li')?.id, button.title]
  }
  const press = async (id: string, title: string) => {
    await list.get(`#${id} [title="${title}"]`).trigger('click')
    await new Promise(done => setTimeout(done))
  }

  expect(list.get('#a [title="Move up"]').attributes()).toHaveProperty('disabled')
  await press('c', 'Move up')
  expect(order()).toEqual(['a', 'c', 'b'])
  expect(focus()).toEqual(['c', 'Move up'])
  expect(list.get('#c [role=status]').text()).toBe('Now 2 of 3')
  // At the top "Move up" is off, so the focus goes to the other button
  await press('c', 'Move up')
  expect(order()).toEqual(['c', 'a', 'b'])
  expect(focus()).toEqual(['c', 'Move down'])
})

it('leaves the list as it is past its ends', () => {
  const list = ['a', 'b']
  expect(moved(list, 0, -1)).toBe(list)
  expect(moved(list, 1, 1)).toBe(list)
  expect(moved(list, 0, 1)).toEqual(['b', 'a'])
})
