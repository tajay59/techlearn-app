import { mount } from '@vue/test-utils'
import { beforeEach, expect, it, vi } from 'vitest'
import type { Router } from 'vue-router'
import NewVersionBar from '@/components/NewVersionBar.vue'
import { partMissing, watchForNewVersion } from './newVersion'

let failed: (error: unknown, to: { path: string; fullPath: string }) => void
const go = vi.fn()
watchForNewVersion({ onError: (f: typeof failed) => (failed = f) } as unknown as Router, go)

const missing = () => window.dispatchEvent(new Event('vite:preloadError'))
const to = (fullPath: string) =>
  failed(new Error('gone'), { path: fullPath.split('?')[0], fullPath })

beforeEach(() => {
  partMissing.value = false
  go.mockClear()
  vi.restoreAllMocks()
})

it('says that the page needs a reload, until the reader puts it off', async () => {
  const bar = mount(NewVersionBar)
  expect(bar.find('button').exists()).toBe(false)
  missing()
  await bar.vm.$nextTick()
  expect(bar.text()).toContain('reload the page')
  await bar.findAll('button')[1].trigger('click')
  expect(bar.find('button').exists()).toBe(false)
})

it('follows a link whose page is missing by loading it from the server', () => {
  missing()
  to('/learn?track=esp32')
  expect(go).toHaveBeenCalledExactlyOnceWith('/learn?track=esp32')
})

it('does not load again and again, nor for another error, nor offline', () => {
  to('/learn')
  missing()
  to(location.pathname)
  vi.spyOn(navigator, 'onLine', 'get').mockReturnValue(false)
  to('/learn')
  expect(go).not.toHaveBeenCalled()
})
