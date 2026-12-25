import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import api from './useApi'
import { useAssets } from './useAssets'

// Answers come when the test says so, in any order
let waiting: { q?: string; answer: (names: string[]) => void; fail: () => void }[]
beforeEach(() => {
  setActivePinia(createPinia())
  waiting = []
  vi.spyOn(api, 'get').mockImplementation(
    (_url, config) =>
      new Promise((resolve, reject) => {
        waiting.push({
          q: (config?.params as { q?: string }).q,
          answer: ids =>
            resolve({
              data: {
                data: ids.map(id => ({ id })),
                meta: { total: ids.length, next_cursor: null },
              },
            } as never),
          fail: () => reject(new Error('late')),
        })
      }),
  )
})

describe('the asset list', () => {
  it('keeps the newest search when an older answer comes later', async () => {
    const { assets, loading, total, fetchAssets } = useAssets()
    const first = fetchAssets()
    const second = fetchAssets({ q: 'pump' })
    expect(waiting.map(w => w.q)).toEqual([undefined, 'pump'])
    waiting[1].answer(['pump'])
    await second
    waiting[0].answer(['a', 'b'])
    await first
    expect(assets.value.map(a => a.id)).toEqual(['pump'])
    expect([total.value, loading.value]).toEqual([1, false])
  })

  it('goes on loading, without an error, when only the older request fails', async () => {
    const { loading, fetchAssets } = useAssets()
    const first = fetchAssets()
    const second = fetchAssets({ q: 'pump' })
    waiting[0].fail()
    await expect(first).resolves.toBeUndefined()
    expect(loading.value).toBe(true)
    waiting[1].fail()
    await expect(second).rejects.toThrow('late')
    expect(loading.value).toBe(false)
  })
})
