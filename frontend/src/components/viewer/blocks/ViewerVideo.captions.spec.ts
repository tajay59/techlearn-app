import { mount } from '@vue/test-utils'
import { afterEach, expect, it, vi } from 'vitest'
import ViewerVideo from './ViewerVideo.vue'

const VTT = 'WEBVTT\n\n00:01.000 --> 00:03.500\nConnect the red wire\n'
afterEach(() => vi.restoreAllMocks())

it('gives an uploaded video its captions, and lets go of them', async () => {
  let made = 0
  const make = vi.spyOn(URL, 'createObjectURL').mockImplementation(() => `blob:${++made}`)
  const free = vi.spyOn(URL, 'revokeObjectURL').mockImplementation(() => {})
  const video = mount(ViewerVideo, {
    props: { sourceType: 'asset', assetId: 'a1', captions: VTT, captionsLanguage: 'es' },
    global: { stubs: { AppIcon: true } },
  })
  expect(video.get('track').attributes()).toMatchObject({
    kind: 'captions',
    src: 'blob:1',
    srclang: 'es',
    label: 'Spanish',
  })
  expect((make.mock.calls[0][0] as Blob).type).toBe('text/vtt')
  await video.setProps({ captions: `${VTT}\n` })
  expect(video.get('track').attributes('src')).toBe('blob:2')
  await video.setProps({ captions: '' })
  expect(video.find('track').exists()).toBe(false)
  expect(free.mock.calls.flat()).toEqual(['blob:1', 'blob:2'])
})
