import type { AnyBlock } from '@/types/tutorial'

/** A copy of a block with an ID of its own, and new ones for the blocks inside
 *  it. What names those (a tab's list, a button that scrolls to one of them)
 *  then names the copies; a button that leads out of the block still does. */
export function copyBlock(block: AnyBlock): AnyBlock {
  const copy = JSON.parse(JSON.stringify(block)) as AnyBlock
  const ids = new Map<unknown, string>()
  const each = (b: AnyBlock, then: (b: AnyBlock) => void) => {
    then(b)
    b.children?.forEach(child => each(child, then))
  }
  each(copy, b => {
    ids.set(b.id, crypto.randomUUID())
    b.id = ids.get(b.id)!
  })
  each(copy, b => {
    const props = b.props as Record<string, any>
    for (const slot of [props.tabs, props.items].flat()) {
      if (Array.isArray(slot?.blockIds))
        slot.blockIds = slot.blockIds.map((id: string) => ids.get(id) ?? id)
    }
    if (b.type === 'button' && ids.has(props.url)) props.url = ids.get(props.url)
  })
  return copy
}
