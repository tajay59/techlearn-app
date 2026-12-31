import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, expect, it } from 'vitest'
import { useBuilderStore } from '@/stores/builder'
import type { TextComponentConfig } from '@/types/blocks/textConfig'
import LevelField from './parts/LevelField.vue'
import TitleConfigPanel from './TitleConfigPanel.vue'

let store: ReturnType<typeof useBuilderStore>
beforeEach(() => {
  setActivePinia(createPinia())
  store = useBuilderStore()
})

const global = { stubs: { AppIcon: true } }
const put = (...blocks: object[]) =>
  (store.pageTree.layout = blocks.map((b, i) => ({
    id: `b${i}`,
    type: 'heading',
    children: [],
    display_order: i,
    ...b,
  })) as never)
const props = () =>
  store.blockById('b0')!.props as { level: string; textConfig: TextComponentConfig }

it('has one level, and says so when an older block has another for screen readers', async () => {
  put({ props: { level: 'h4', textConfig: { content: { semanticTag: 'h1', maxWidth: '600px' } } } })
  const field = mount(LevelField, {
    props: { block: store.blockById('b0')!, levels: ['h1', 'h2', 'h3', 'h4'] },
    global,
  })
  expect(field.text()).toContain('get H1 here')
  await field.find('button.link').trigger('click')
  expect(props()).toEqual({ level: 'h4', textConfig: { content: { maxWidth: '600px' } } })

  await field.setProps({ block: store.blockById('b0')! })
  expect(field.text()).not.toContain('Screen readers')
  await field
    .findAll('button')
    .find(b => b.text() === 'H3')!
    .trigger('click')
  expect(props().level).toBe('h3')
})

it('opens on the words, and warns about a second H1 made with the level', () => {
  put({ props: { text: 'Ohm’s law', level: 'h1' } }, { props: { level: 'h1' } }, { props: {} })
  const panel = mount(TitleConfigPanel, {
    props: {
      blockId: 'b0',
      configKey: 'textConfig',
      label: 'Heading',
      modelValue: undefined,
      textValue: 'Ohm’s law',
    },
    global: {
      stubs: {
        ...global.stubs,
        VTextarea: { props: ['modelValue'], template: '<textarea :value="modelValue" />' },
      },
    },
  })
  expect(panel.find('textarea').element.value).toBe('Ohm’s law')
  expect(panel.text()).not.toContain('Screen readers and search')
  expect((panel.vm as unknown as { h1Count: number }).h1Count).toBe(1)
})
