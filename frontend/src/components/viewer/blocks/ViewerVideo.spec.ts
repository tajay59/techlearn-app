import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import ViewerVideo from './ViewerVideo.vue'

function video(assetId = 'a1') {
  return mount(ViewerVideo, {
    props: { sourceType: 'asset', assetId },
    global: { stubs: { AppIcon: true } },
  })
}

describe('a video from the asset library', () => {
  it('plays the file readers get', () => {
    const block = video()
    expect(block.get('video').attributes('src')).toBe('/media/a1')
    expect(block.find('[role="status"]').exists()).toBe(false)
  })

  it('says so when the file cannot be played, until another is chosen', async () => {
    const block = video()
    await block.get('video').trigger('error')
    expect(block.find('video').exists()).toBe(false)
    expect(block.get('[role="status"]').text()).toContain('try again in a few minutes')

    await block.setProps({ assetId: 'a2' })
    expect(block.get('video').attributes('src')).toBe('/media/a2')
  })
})
