import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import api from './useApi'
import { TranscodeTimeoutError, useAssets } from './useAssets'

// Answers come when the test says so, in any order
let waiting: { q?: string; answer: (names: string[]) => void; fail: () => void }[]
describe('the asset list', () => {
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

class Upload {
  status = 202
  responseText = JSON.stringify({ asset_id: 'v1' })
  upload = {}
  onload?: () => void
  open() {}
  setRequestHeader() {}
  send() {
    this.onload?.()
  }
}

describe('an upload', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.useFakeTimers()
    vi.stubGlobal('XMLHttpRequest', Upload)
  })
  afterEach(() => {
    vi.useRealTimers()
    vi.unstubAllGlobals()
  })

  it('lists a video that takes long to convert, so that it can be used', async () => {
    vi.spyOn(api, 'get').mockImplementation(((url: string) =>
      Promise.resolve({
        data: url.endsWith('/status')
          ? { transcode_status: 'processing' }
          : { id: 'v1', transcode_status: 'processing' },
      })) as never)
    const { assets, uploadAsset } = useAssets()
    const upload = uploadAsset(new File(['x'], 'long.mp4', { type: 'video/mp4' }))
    const failed = expect(upload).rejects.toBeInstanceOf(TranscodeTimeoutError)
    await vi.advanceTimersByTimeAsync(20 * 60_000)
    await failed
    expect(assets.value.map(a => a.id)).toEqual(['v1'])
  })
})
