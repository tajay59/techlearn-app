import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import api from '@/composables/useApi'
import { TranscodeTimeoutError, useAssets } from './useAssets'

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
