import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, expect, it, vi } from 'vitest'
import type { SeriesItemState } from '@/types/series'
import SeriesPartsEditor from './SeriesPartsEditor.vue'

const { get } = vi.hoisted(() => ({ get: vi.fn() }))
vi.mock('@/composables/useApi', () => ({ default: { get } }))

const tutorial = (id: string, series_id: string | null = null) => ({
  id,
  title: `Lesson ${id}`,
  slug: id,
  status: 'draft',
  author_id: 'me',
  author_name: 'Me',
  series_id,
})

let editor: ReturnType<typeof mountEditor>
function mountEditor() {
  const wrapper = mount(SeriesPartsEditor, {
    attachTo: document.body,
    props: {
      seriesId: 's',
      canAddOthers: false,
      modelValue: [] as SeriesItemState[],
      'onUpdate:modelValue': (modelValue: SeriesItemState[]) => wrapper.setProps({ modelValue }),
    },
    global: { stubs: { AppIcon: true } },
  })
  return wrapper
}
afterEach(() => editor.unmount())

async function press(label: string) {
  const button = editor.find<HTMLButtonElement>(`[aria-label="${label}"]`)
  button.element.focus()
  await button.trigger('click')
  await flushPromises()
}
const focused = () =>
  document.activeElement?.getAttribute('aria-label') ?? document.activeElement?.id

it('keeps the keyboard in the list while tutorials are added and taken out', async () => {
  get.mockResolvedValue({
    data: [tutorial('a'), tutorial('b'), tutorial('taken', 'another'), tutorial('c')],
  })
  editor = mountEditor()
  await editor.find('input').trigger('focus')
  await flushPromises()

  await press('Add Lesson b')
  expect(focused()).toBe('Add Lesson c') // not the one that can't be added
  expect(editor.find('[aria-live]').text()).toBe('Lesson b added as part 1')
  await press('Add Lesson c')
  expect(focused()).toBe('Add Lesson a')
  await press('Add Lesson a')
  expect(focused()).toBe('series-add-search')

  await press('Take Lesson a out of the series')
  expect(focused()).toBe('Take Lesson c out of the series')
  await press('Take Lesson c out of the series')
  await press('Take Lesson b out of the series')
  expect(focused()).toBe('series-add-search')
})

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
  editor = mount(SeriesPartsEditor, {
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
