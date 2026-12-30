import { mount } from '@vue/test-utils'
import { expect, it } from 'vitest'
import type { SeriesItemState } from '@/types/series'
import SeriesPartsEditor from './SeriesPartsEditor.vue'

it('says what readers get for each part', () => {
  const part = (status: string | null): SeriesItemState => ({
    tutorial_id: String(status),
    title: 'Part',
    current_title: null,
    slug: null,
    status: status as SeriesItemState['status'],
    author_id: null,
    author_name: null,
    read_time_minutes: null,
  })
  const editor = mount(SeriesPartsEditor, {
    props: {
      seriesId: null,
      canAddOthers: false,
      modelValue: ['published', 'draft', 'archived', null].map(part),
    },
    global: { stubs: { AppIcon: true } },
  })
  const rows = editor.findAll('[data-row]').map(r => r.find('p + p').text())
  expect(rows[0]).toBe('Published')
  expect(rows[1]).toContain('readers see “coming soon”')
  expect(rows[2]).toContain('left out of the series page')
  expect(rows[3]).toContain('Deleted')
  expect(rows[3]).toContain('take it out before you save')
})
