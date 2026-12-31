import { mount } from '@vue/test-utils'
import { afterEach, expect, it } from 'vitest'
import { nextTick, ref } from 'vue'
import ViewerHeading from '@/components/viewer/blocks/ViewerHeading.vue'
import ViewerParagraph from '@/components/viewer/blocks/ViewerParagraph.vue'
import ViewerSectionHeading from '@/components/viewer/blocks/ViewerSectionHeading.vue'
import { pageViewKey, type PageView } from './usePageView'

const before = window.innerWidth
async function resize(width: number) {
  Object.defineProperty(window, 'innerWidth', { value: width, configurable: true })
  window.dispatchEvent(new Event('resize'))
  await nextTick()
}
afterEach(() => resize(before))

const textConfig = {
  typography: { fontSize: { desktop: '40px', tablet: '30px', mobile: '16px' } },
  responsive: { hideOnMobile: true },
  accessibility: { ariaLabel: 'Wiring', role: 'banner' },
}

it.each([
  ['heading', ViewerHeading, 'h2'],
  ['section heading', ViewerSectionHeading, 'h2'],
  ['paragraph', ViewerParagraph, '.prose-content'],
])('a %s has the size for the screen, and is hidden where it is set so', async (_n, part, at) => {
  await resize(1280)
  const text = mount(part as typeof ViewerHeading, { props: { text: 'Wire it', textConfig } })
  const size = () => (text.get(at).element as HTMLElement).style.fontSize
  expect(size()).toBe('40px')
  await resize(1023)
  expect(size()).toBe('30px')
  await resize(767)
  if (at === 'h2' && part === ViewerSectionHeading) {
    expect(text.find('h2').exists()).toBe(false)
    expect(text.text()).toBe('01') // its number has its own settings
  } else expect(text.text()).toBe('')
})

it('a heading has its label, and no role that could take the heading away', async () => {
  await resize(1280)
  const heading = mount(ViewerHeading, { props: { text: 'Wire it', textConfig } })
  expect(heading.get('h2').attributes()).toMatchObject({ 'aria-label': 'Wiring' })
  expect(heading.get('h2').attributes('role')).toBeUndefined()
})

it('in the builder it stays while it is edited, and the phone view is a phone', async () => {
  await resize(1280)
  const view = ref<PageView>({ editing: true })
  const heading = mount(ViewerHeading, {
    props: { text: 'Wire it', textConfig },
    global: { provide: { [pageViewKey as symbol]: view } },
  })
  view.value = { editing: true, width: 375 }
  await nextTick()
  expect((heading.get('h2').element as HTMLElement).style.fontSize).toBe('16px')
  view.value = { width: 375 }
  await nextTick()
  expect(heading.find('h2').exists()).toBe(false)
})
