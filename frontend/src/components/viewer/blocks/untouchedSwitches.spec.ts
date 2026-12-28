import { shallowMount } from '@vue/test-utils'
import { expect, it, vi } from 'vitest'
import ViewerCodeBlock from './ViewerCodeBlock.vue'
import ViewerHero from './ViewerHero.vue'
import ViewerSectionHeading from './ViewerSectionHeading.vue'

vi.mock('@/composables/useShiki', async original => ({
  ...(await original<object>()),
  useShiki: () => ({ getHighlighter: async () => ({}) }),
  highlight: () => '',
}))
globalThis.ResizeObserver ??= class {
  observe() {}
  unobserve() {}
  disconnect() {}
} as unknown as typeof ResizeObserver

const hero = { title: 'Title', subtitle: 'What it is about', cta_label: 'Start' }

it('shows the subtitle and the button of a hero whose switches were never used', () => {
  const text = shallowMount(ViewerHero, { props: hero }).text()
  expect(text).toContain('What it is about')
  expect(text).toContain('Start')
})

it('hides them when they are switched off', () => {
  const props = { ...hero, subtitleVisible: false, ctaVisible: false }
  expect(shallowMount(ViewerHero, { props }).text()).toBe('Title')
})

it.each([ViewerHero, ViewerSectionHeading])('plays a background video, without sound', block => {
  const play = vi.spyOn(HTMLMediaElement.prototype, 'play').mockResolvedValue()
  vi.spyOn(HTMLMediaElement.prototype, 'load').mockImplementation(() => {})
  const video = shallowMount(block as typeof ViewerHero, {
    props: { title: 'Title', bgType: 'video', bgVideoAssetId: 'a1' },
  }).get('video').element
  expect([video.autoplay, video.muted, video.loop]).toEqual([true, true, true])
  play.mockRestore()
})

it('wraps the lines of code only when asked to', async () => {
  const code = shallowMount(ViewerCodeBlock, { props: { code: 'x' } })
  expect(code.find('.wrap-lines').exists()).toBe(false)
  await code.setProps({ wrap: true })
  expect(code.find('.wrap-lines').exists()).toBe(true)
})
