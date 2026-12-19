// Element names that come from author data (Security model TH-64).
//
// A heading's `level` and a text config's `semanticTag` choose the element
// with <component :is>. Vue creates whatever element it is given, and a
// <script> created that way runs: a heading saved with level "script" ran its
// text as script for every reader. So only these names are used; anything
// else gets the block's default. tutorial-svc refuses the rest on save too
// (models/block_props.py).
import type { SemanticTag } from '@/types/blocks/textConfig'

export const TEXT_TAGS: readonly SemanticTag[] = ['h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'p', 'span']

/** value if it names an allowed text element, otherwise fallback. */
export function textTag(value: unknown, fallback: SemanticTag): SemanticTag {
  return typeof value === 'string' && (TEXT_TAGS as readonly string[]).includes(value)
    ? (value as SemanticTag)
    : fallback
}
