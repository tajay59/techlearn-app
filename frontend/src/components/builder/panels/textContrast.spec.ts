import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, expect, it } from 'vitest'
import { createVuetify } from 'vuetify'
import { useBuilderStore } from '@/stores/builder'
import TitleConfigPanel from './TitleConfigPanel.vue'

let store: ReturnType<typeof useBuilderStore>
beforeEach(() => {
  setActivePinia(createPinia())
  store = useBuilderStore()
})

function panel(type: string, props: object, style: object, more = {}) {
  store.pageTree.layout = [{ id: 'b', type, props, style, children: [], display_order: 0 }] as never
  return mount(TitleConfigPanel, {
    props: { blockId: 'b', configKey: 'textConfig', label: 'Text', modelValue: undefined, ...more },
    global: { plugins: [createVuetify()], stubs: { AppIcon: true } },
  })
}
const warning = (page: ReturnType<typeof panel>) => page.find('[role=status]').text()

it('warns beside the colour when a text is hard to read on its block', async () => {
  const page = panel('paragraph', {}, { backgroundColor: '#10243f' })
  expect(warning(page)).toMatch(/Hard to read here:\s+1\.\d:1\. Aim for 4\.5:1/)
  await page.setProps({ modelValue: { typography: { color: '#ffffff' } } })
  expect(warning(page)).toBe('')
})

it('knows that the text of a hero is white, and that a title is large', () => {
  const dark = { heroProps: {}, configKey: 'titleConfig' }
  expect(warning(panel('hero', {}, { backgroundColor: '#10243f' }, dark))).toBe('')
  expect(warning(panel('hero', {}, { backgroundColor: '#ffffff' }, dark))).toContain('Aim for 3:1')
})
