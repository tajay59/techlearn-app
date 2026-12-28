import { mount } from '@vue/test-utils'
import { createPinia } from 'pinia'
import { expect, it } from 'vitest'
import { createVuetify } from 'vuetify'
import type { AnyBlock } from '@/types/tutorial'
import ViewerCodeBlock from './blocks/ViewerCodeBlock.vue'
import ViewerBlock from './ViewerBlock.vue'

const show = (block: object) =>
  mount(ViewerBlock, {
    props: { block: { id: 'b', children: [], ...block } as unknown as AnyBlock, tutorialId: 't' },
    global: { plugins: [createPinia(), createVuetify()], stubs: { AppIcon: true } },
  })
const text = (id: string, visible = true) => ({
  id,
  type: 'paragraph',
  visible,
  props: { text: `Text ${id}.` },
  children: [],
})
const times = (html: string, id: string) => html.split(`Text ${id}.`).length - 1

it.each([
  ['tabs', 'tabs', {}],
  ['accordion', 'items', { default_open: ['1'] }],
])('%s show each block once, and no hidden one', async (type, list, more) => {
  const page = show({
    type,
    props: { [list]: [{ id: '1', blockIds: ['a', 'a', 'h'] }], ...more },
    children: [text('a'), text('h', false)],
  })
  await page.vm.$nextTick()
  await page.vm.$nextTick()
  expect(times(page.html(), 'a')).toBe(1)
  expect(times(page.html(), 'h')).toBe(0)
})

it('highlights no more lines than the code has', () => {
  const page = show({ type: 'code_block', props: { code: 'a\nb', highlight_lines: '2-999999999' } })
  expect(page.findComponent(ViewerCodeBlock).props('highlightLines')).toEqual([2])
})
