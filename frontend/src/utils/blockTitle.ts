import type { AnyBlock } from '@/types/tutorial'

/** What a block is called in the builder: its own words, or its kind. */
export function blockTitle(block: AnyBlock): string {
  const p = block.props as Record<string, unknown>
  const words = [p.title, p.text, p.label, p.topic].find(w => typeof w === 'string' && w.trim())
  return (words as string | undefined)?.trim() ?? blockKind(block)
}

/** "comparison_table" as "Comparison table". */
export function blockKind(block: AnyBlock): string {
  const kind = block.type.replace(/_/g, ' ')
  return kind.charAt(0).toUpperCase() + kind.slice(1)
}
