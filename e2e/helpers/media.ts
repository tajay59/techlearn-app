import { expect, type Locator } from '@playwright/test'
import { inWebKit } from './env.ts'

/** A video that can play: the seed's clip, which lasts five seconds. */
export async function expectClip(video: Locator): Promise<void> {
  if (inWebKit(video.page().context())) {
    // WebKit's media player refuses the test stack's own certificate, and has
    // no switch for it. So look at what it would be given: Safari plays a video
    // only from a server that sends it in parts.
    const address = await video.evaluate((v: HTMLVideoElement) => v.src)
    const part = await video.page().request.get(address, { headers: { Range: 'bytes=0-99' } })
    expect(part.status()).toBe(206)
    expect(part.headers()['content-type']).toBe('video/mp4')
    return
  }
  await expect
    .poll(() => video.evaluate((v: HTMLVideoElement) => v.duration), { timeout: 20_000 })
    .toBeGreaterThan(4)
}
