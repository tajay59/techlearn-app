import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import type { RouteLocationNormalized } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { guard } from './guard'

let answer: () => void
beforeEach(() => {
  vi.useFakeTimers()
  setActivePinia(createPinia())
  vi.spyOn(useAuthStore(), 'init').mockReturnValue(new Promise(done => (answer = done)))
})
afterEach(() => vi.useRealTimers())

/** Starts going to a page, and tells what was decided, once it is. */
function going(meta: object) {
  const state: { decided?: unknown } = {}
  void guard({ meta, fullPath: '/mine?a=1' } as RouteLocationNormalized).then(to => {
    state.decided = to
  })
  return state
}

it('opens a public page after two seconds when the session check hangs', async () => {
  const page = going({})
  await vi.advanceTimersByTimeAsync(1900)
  expect(page.decided).toBeUndefined()
  await vi.advanceTimersByTimeAsync(200)
  expect(page.decided).toBe(true)
})

it('opens a public page as soon as the answer is there', async () => {
  const page = going({})
  answer()
  await vi.advanceTimersByTimeAsync(0)
  expect(page.decided).toBe(true)
})

it.each([
  [{ requiresAuth: true }, { path: '/login', query: { redirect: '/mine?a=1' } }],
  [{ roles: ['admin'] }, '/'],
])('waits for the answer before it decides about %o', async (meta, end) => {
  const page = going(meta)
  await vi.advanceTimersByTimeAsync(10_000)
  expect(page.decided).toBeUndefined()
  answer()
  await vi.advanceTimersByTimeAsync(0)
  expect(page.decided).toEqual(end)
})
