import { shallowMount } from '@vue/test-utils'
import { expect, it } from 'vitest'
import type { PageTree } from '@/types/tutorial'
import PageBlocks from './PageBlocks.vue'

const block = (id: string, display_order: number, w: number, visible = true) => ({
  id,
  type: 'paragraph',
  props: {},
  grid: { x: 0, y: 0, w, h: 1 },
  display_order,
  visible,
})
const pageTree = {
  schema_version: '1.8',
  layout: [block('b', 1, 6), block('hidden', 2, 12, false), block('a', 0, 12)],
} as unknown as PageTree
const show = (more = {}) =>
  shallowMount(PageBlocks, { props: { pageTree, tutorialId: 't', ...more } })
const canvas = (page: ReturnType<typeof show>) => page.find('.tutorial-canvas')
const blocks = (page: ReturnType<typeof show>) => page.findAll('[data-block-id]')

it('shows the visible blocks in their order, at their width', () => {
  const page = show()
  expect(blocks(page).map(b => b.attributes('data-block-id'))).toEqual(['a', 'b'])
  expect(blocks(page)[1].classes()).toContain('md:col-span-6')
  expect(canvas(page).element.tagName).toBe('MAIN')
  expect(canvas(page).attributes('style')).toContain('max-width: 56rem')
})

it('is as narrow as a phone, with every block at full width, in the mobile preview', () => {
  const page = show({ phone: 375, as: 'div' })
  expect(canvas(page).attributes('style')).toContain('max-width: 375px')
  expect(blocks(page)[1].classes()).toContain('col-span-12')
  expect(blocks(page)[1].classes()).not.toContain('md:col-span-6')
})
