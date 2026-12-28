import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, expect, it } from 'vitest'
import { useBuilderStore } from '@/stores/builder'
import LookRow from './LookRow.vue'

let store: ReturnType<typeof useBuilderStore>
beforeEach(() => {
  setActivePinia(createPinia())
  store = useBuilderStore()
})

const row = (id: string) => {
  const page = mount(LookRow, { props: { block: store.blockById(id)! } })
  const button = (name: string) => page.findAll('button').find(b => b.text() === name)!
  return {
    off: () =>
      ['Paste', 'Reset'].filter(name => button(name).attributes('aria-disabled') === 'true'),
    press: async (name: string) => {
      await button(name).trigger('click')
      await page.setProps({ block: store.blockById(id)! })
      return page.find('[role=status]').text()
    },
  }
}

it('copies, pastes and resets a look, one step for Undo each', async () => {
  const [a, b, c] = [
    store.addBlock('callout', { variant: 'note', body: 'One' }),
    store.addBlock('callout', { variant: 'tip', body: 'Two' }),
    store.addBlock('image', { alt: 'A board' }),
  ]
  store.updateStyle(a, 'backgroundColor', '#102030')
  store.updateProp(a, 'accentSide', 'top')

  const [first, second, picture] = [row(a), row(b), row(c)]
  expect(second.off()).toEqual(['Paste', 'Reset'])
  expect(await first.press('Copy')).toContain('Look copied')
  expect(first.off()).toEqual(['Paste']) // it is its own look

  expect(await second.press('Paste')).toBe('Look pasted.')
  expect(store.blockById(b)).toMatchObject({
    style: { backgroundColor: '#102030' },
    props: { variant: 'tip', body: 'Two', accentSide: 'top' },
  })
  expect(await picture.press('Paste')).toContain('another kind of block')
  expect(store.blockById(c)!.props).toEqual({ alt: 'A board' })

  expect(await second.press('Reset')).toContain('Look reset')
  expect(store.blockById(b)!.props).toEqual({ variant: 'tip', body: 'Two' })
  store.undo()
  expect(store.blockById(b)!.props).toMatchObject({ accentSide: 'top' })
})
