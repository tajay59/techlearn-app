import { flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { IMAGE_MAX_MB } from '@/composables/useAssets'
import { useAuthStore } from '@/stores/auth'
import { useUploadQueue } from './useUploadQueue'

const get = vi.hoisted(() => vi.fn())
vi.mock('@/composables/useApi', () => ({ default: { get } }))

/** An upload that waits until the test answers it. */
class Xhr {
  static all: Xhr[] = []
  upload: { onprogress?: (e: unknown) => void } = {}
  status = 0
  responseText = ''
  onload?: () => void
  onerror?: () => void
  onabort?: () => void
  open = vi.fn()
  setRequestHeader = vi.fn()
  send = vi.fn(() => void Xhr.all.push(this))
  abort = () => this.onabort?.()
  answer(status: number, body: unknown) {
    this.status = status
    this.responseText = JSON.stringify(body)
    this.onload?.()
  }
}
const file = (name: string, type: string, mb = 0) => {
  const f = new File(['x'], name, { type })
  Object.defineProperty(f, 'size', { value: mb * 1024 * 1024 })
  return f
}

beforeEach(() => {
  vi.useFakeTimers()
  Xhr.all = []
  vi.stubGlobal('XMLHttpRequest', Xhr)
  setActivePinia(createPinia())
  vi.spyOn(useAuthStore(), 'freshToken').mockResolvedValue('t')
})
afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

describe('the upload queue', () => {
  it('sends one file at a time and hands each over when it is ready', async () => {
    const ready = vi.fn()
    const q = useUploadQueue(ready)
    get.mockImplementation((url: string) =>
      Promise.resolve({
        data: url.endsWith('/status') ? { transcode_status: 'ready' } : { id: 'a1' },
      }),
    )
    q.addToQueue([file('a.png', 'image/png'), file('b.png', 'image/png')])
    await flushPromises()
    expect(Xhr.all).toHaveLength(1)

    Xhr.all[0].upload.onprogress?.({ lengthComputable: true, loaded: 1, total: 2 })
    expect(q.uploadQueue.value[0].progress).toBe(50)
    Xhr.all[0].answer(202, { asset_id: 'a1' })
    await vi.advanceTimersByTimeAsync(1000)
    expect(ready).toHaveBeenCalledExactlyOnceWith({ id: 'a1' })
    expect(q.uploadQueue.value.map(r => r.status)).toEqual(['done', 'uploading'])
    expect(Xhr.all).toHaveLength(2)
  })

  it('refuses a picture over the limit without sending it', async () => {
    const q = useUploadQueue(vi.fn())
    q.addToQueue([file('big.png', 'image/png', IMAGE_MAX_MB + 1)])
    await flushPromises()
    expect(Xhr.all).toHaveLength(0)
    expect(q.uploadQueue.value[0]).toMatchObject({ status: 'error' })
  })

  it('goes on with the next file after a failed and a cancelled one', async () => {
    const q = useUploadQueue(vi.fn())
    q.addToQueue(['a', 'b', 'c'].map(n => file(`${n}.png`, 'image/png')))
    await flushPromises()
    Xhr.all[0].answer(500, {})
    await flushPromises()
    q.cancelCurrentUpload()
    await flushPromises()
    expect(q.uploadQueue.value.map(r => r.status)).toEqual(['error', 'cancelled', 'uploading'])
    q.clearDoneRows()
    expect(q.uploadQueue.value.map(r => r.file.name)).toEqual(['c.png'])
  })
})
