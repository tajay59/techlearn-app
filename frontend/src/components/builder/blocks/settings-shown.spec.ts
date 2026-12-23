import { createPinia, setActivePinia } from 'pinia'
import { shallowMount, type VueWrapper } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { Component } from 'vue'
import ViewerAnnotatedCode from '@/components/viewer/blocks/ViewerAnnotatedCode.vue'
import ViewerCodeBlock from '@/components/viewer/blocks/ViewerCodeBlock.vue'
import ViewerMermaid from '@/components/viewer/blocks/ViewerMermaid.vue'
import ViewerQuiz from '@/components/viewer/blocks/ViewerQuiz.vue'
import ViewerSerialMonitor from '@/components/viewer/blocks/ViewerSerialMonitor.vue'
import type { AnyBlock } from '@/types/tutorial'
import BuilderAnnotatedCode from './BuilderAnnotatedCode.vue'
import BuilderCodeBlock from './BuilderCodeBlock.vue'
import BuilderMermaid from './BuilderMermaid.vue'
import BuilderSerialMonitor from './BuilderSerialMonitor.vue'

vi.mock('vue-router', () => ({
  useRouter: () => ({ push: vi.fn(), currentRoute: { value: { fullPath: '/' } } }),
}))
// The colours of code need WebAssembly, and aren't what is tested here.
vi.mock('@/composables/useShiki', async original => ({
  ...(await original<object>()),
  useShiki: () => ({ getHighlighter: async () => ({}) }),
  highlight: () => '',
}))

// The builder's store gives a block a new `props` object on every change; the
// block on the page must show it at once, not after a reload.
const block = (type: string, props: Record<string, unknown>) =>
  ({ id: 'one', type, props, visible: true }) as unknown as AnyBlock

describe('a block shows its settings as they change', () => {
  beforeEach(() => setActivePinia(createPinia()))

  it.each([
    ['annotated_code', BuilderAnnotatedCode, ViewerAnnotatedCode, 'code', 'code'],
    ['code_block', BuilderCodeBlock, ViewerCodeBlock, 'code', 'code'],
    ['mermaid_diagram', BuilderMermaid, ViewerMermaid, 'diagram_source', 'source'],
    ['serial_monitor', BuilderSerialMonitor, ViewerSerialMonitor, 'theme', 'theme'],
  ])('%s', async (type, builder, viewer, setting, prop) => {
    const wrapper = shallowMount(builder as Component, {
      props: { block: block(type, { [setting]: 'before' }), preview: true },
    })
    const shown = () =>
      (wrapper.findComponent(viewer as Component) as VueWrapper).props()[prop as never]
    expect(shown()).toBe('before')
    await wrapper.setProps({ block: block(type, { [setting]: 'after' }) })
    expect(shown()).toBe('after')
  })

  it('quiz', async () => {
    const wrapper = shallowMount(ViewerQuiz, {
      props: { block: block('quiz', { questions: [] }), tutorialId: 'none' },
      global: { stubs: { RouterLink: true } },
    })
    await wrapper.setProps({
      block: block('quiz', { questions: [{ question_text: 'New?', options: [{ text: 'Yes' }] }] }),
    })
    expect(wrapper.text()).toContain('New?')
    expect(wrapper.text()).toContain('Yes')
  })
})
