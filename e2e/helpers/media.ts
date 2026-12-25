import { expect, type Locator } from '@playwright/test'
import { inWebKit } from './env.ts'

/** A video that can play: the seed's clip, which lasts five seconds. `plays`
 *  plays it too, with its sound, and moves on to the last second. */
export async function expectClip(video: Locator, { plays = false } = {}): Promise<void> {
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
  if (!plays) return
  await video.evaluate(async (v: HTMLVideoElement) => {
    v.muted = true // or the browser refuses to play before a click
    await v.play()
  })
  const at = () => video.evaluate((v: HTMLVideoElement) => v.currentTime)
  await expect.poll(at).toBeGreaterThan(0.2)
  const sound = () =>
    video.evaluate((v: any) => !!v.mozHasAudio || v.webkitAudioDecodedByteCount > 0)
  await expect.poll(sound).toBe(true)
  await video.evaluate((v: HTMLVideoElement) => void (v.currentTime = 4))
  await expect.poll(at).toBeGreaterThanOrEqual(4)
}
