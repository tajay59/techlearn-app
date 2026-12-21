// Simulation blocks: the six types an author can switch between, and the
// frame's height as the reader sees it.

export const SIM_BLOCK_TYPES = [
  'sim_electronics', 'sim_physics', 'sim_embedded', 'sim_signal', 'sim_weather', 'sim_control',
] as const

export const SIM_HEIGHT = { min: 200, max: 1200, default: 480 } as const

/** The frame's height in pixels, from a block's `height` ("640px", "640" or
 *  640). Anything else gives the default; values outside the range are
 *  brought into it. */
export function simHeight(value: unknown): number {
  const text = typeof value === 'number' ? String(value) : typeof value === 'string' ? value.trim() : ''
  const match = /^(\d{1,5})(px)?$/.exec(text)
  if (!match) return SIM_HEIGHT.default
  return Math.min(SIM_HEIGHT.max, Math.max(SIM_HEIGHT.min, Number(match[1])))
}
