import { flushPromises, shallowMount } from '@vue/test-utils'
import gsap from 'gsap'
import { afterEach, expect, it, vi } from 'vitest'
import ViewerCarousel from './ViewerCarousel.vue'
import ViewerHero from './ViewerHero.vue'
import ViewerSerialMonitor from './ViewerSerialMonitor.vue'

const less = (matches: boolean) =>
  vi.spyOn(window, 'matchMedia').mockReturnValue({
    matches,
    addEventListener: vi.fn(),
    addListener: vi.fn(),
  } as unknown as MediaQueryList)

afterEach(() => vi.restoreAllMocks())

const hero = {
  title: 'Ohm',
  badgeVisible: true,
  badgeText: 'New',
  bgType: 'image',
  bgImage: '/p',
  bgImageAnimation: 'ken-burns-in',
} as const

it.each([
  [false, true],
  [true, false],
])('with less motion %s, a hero moves: %s', (calm, moves) => {
  less(calm)
  const tweens = [vi.spyOn(gsap, 'to'), vi.spyOn(gsap, 'fromTo'), vi.spyOn(gsap, 'set')]
  const page = shallowMount(ViewerHero, { props: hero })
  expect(tweens.some(t => t.mock.calls.length > 0)).toBe(moves)
  page.unmount()
})

it('a serial monitor writes whole lines, once, for a reader who wants less motion', async () => {
  less(true)
  const lines = [{ text: 'Temp: 21.5', delay_ms: 0 }]
  const page = shallowMount(ViewerSerialMonitor, {
    props: { lines, autoPlay: true, loop: true } as never,
  })
  await flushPromises()
  expect(page.text().split('Temp: 21.5')).toHaveLength(2)
  page.unmount()
})

it('a carousel waits for the reader', () => {
  const cycles = (calm: boolean) => {
    less(calm)
    const page = shallowMount(ViewerCarousel, {
      props: { cycle: true, slides: [{ id: '1', src: '/a' }] } as never,
      global: { stubs: { VCarousel: { props: ['cycle'], template: '<i :data-cycle="cycle" />' } } },
    })
    return page.find('[data-cycle]').attributes('data-cycle')
  }
  expect([cycles(false), cycles(true)]).toEqual(['true', 'false'])
})
