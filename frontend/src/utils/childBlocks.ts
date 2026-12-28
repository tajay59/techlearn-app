import type { AnyBlock } from '@/types/tutorial'

/** The blocks to show in each tab or accordion item, in the same order as
 *  `slots`. A block is shown once, in the first place that names it, so a page
 *  can't make a reader's browser draw the same block again and again. Blocks
 *  that the author has hidden are left out. */
export function childBlocks(
  children: AnyBlock[] | undefined,
  slots: { blockIds?: string[] }[],
): AnyBlock[][] {
  const left = new Map((children ?? []).map(c => [c.id, c]))
  return slots.map(slot => {
    const own: AnyBlock[] = []
    for (const id of slot.blockIds ?? []) {
      const child = left.get(id)
      left.delete(id)
      if (child && child.visible !== false) own.push(child)
    }
    return own
  })
}
