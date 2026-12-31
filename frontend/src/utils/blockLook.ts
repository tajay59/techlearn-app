import type { AnyBlock, BlockStyle } from '@/types/tutorial'
import { blockDefaults } from './blockDefaults'

/** How a block looks, without what it says: its box (the Container tab), and
 *  the settings of its own kind that only change its appearance. */
export interface BlockLook {
  type: string
  style: BlockStyle | null
  props: Record<string, unknown>
}

/** The Container tab's settings that are kept beside the style. */
const BOX = [
  '_bgType',
  '_bgGradientStops',
  '_bgGradientAngle',
  '_bgImage',
  '_bgFit',
  '_overlayColor',
  '_overlayOpacity',
]

/** Taken over only between blocks of the same kind. The kind of a callout or
 *  note isn't here: it says what the text is, such as a warning. */
const OWN: Record<string, string[]> = {
  annotated_code: ['theme', 'line_height', 'line_numbers'],
  button: ['alignment', 'block', 'color', 'elevation', 'rounded', 'size', 'variant'],
  callout: ['accentSide', 'accentWidth'],
  carousel: ['carouselHeight', 'progressColor'],
  code_block: ['theme', 'line_height', 'line_numbers', 'wrap'],
  comparison_table: [
    'header_bg',
    'header_color',
    'highlight_best_color',
    'highlight_worst_color',
    'sticky_label_col',
    'striped',
  ],
  image: ['alignment', 'fit', 'height', 'imageBorderRadius', 'opacity', 'width'],
  paragraph: ['alignment'],
  procedure: ['connector', 'connector_color', 'density', 'step_color', 'step_size'],
  serial_monitor: ['cursor_style', 'font_size', 'height', 'theme'],
  table: [
    'bordered',
    'compact',
    'fixedHeader',
    'headerBg',
    'headerColor',
    'striped',
    'tableHeight',
  ],
  tabs: ['min_height', 'tab_style'],
  timeline: ['line_color', 'line_inset'],
  video: ['aspectRatio', 'videoBorderRadius', 'videoHeight'],
}

/** Settings of a text, with parts that aren't its look. */
const TEXTS: Record<string, string[]> = {
  heading: ['textConfig'],
  paragraph: ['textConfig'],
  section_heading: ['textConfig', 'numberConfig'],
}
const LOOK_OF_TEXT = ['typography', 'layout', 'appearance']

/** The hero keeps its box in settings of its own, and a page has one. */
export const hasLook = (type: string) => type !== 'hero'

const copy = <T>(value: T): T =>
  value === undefined ? value : (JSON.parse(JSON.stringify(value)) as T)
const only = (from: Record<string, unknown> | undefined, keys: string[]) =>
  Object.fromEntries(keys.filter(k => from?.[k] !== undefined).map(k => [k, copy(from![k])]))
const without = (from: Record<string, unknown> | undefined, keys: string[]) =>
  Object.fromEntries(Object.entries(from ?? {}).filter(([k]) => !keys.includes(k)))
const part = (props: Record<string, unknown>, key: string) =>
  props[key] as Record<string, unknown> | undefined

export function lookOf(block: Pick<AnyBlock, 'type' | 'style'> & { props: object }): BlockLook {
  const props = block.props as Record<string, unknown>
  const look = only(props, [...BOX, ...(OWN[block.type] ?? [])])
  for (const key of TEXTS[block.type] ?? []) {
    const text = only(part(props, key), LOOK_OF_TEXT)
    if (Object.keys(text).length) look[key] = text
  }
  return { type: block.type, style: copy(block.style) ?? null, props: look }
}

/** The style and settings that give a block this look; everything else of the
 *  block stays. A look from another kind of block brings only its box. */
export function withLook(block: AnyBlock, look: BlockLook) {
  const same = block.type === look.type
  const props = block.props as Record<string, unknown>
  const keys = [...BOX, ...(same ? (OWN[block.type] ?? []) : [])]
  const next = { ...without(props, keys), ...only(look.props, keys) }
  for (const key of same ? (TEXTS[block.type] ?? []) : []) {
    const text = { ...without(part(props, key), LOOK_OF_TEXT), ...copy(part(look.props, key)) }
    if (Object.keys(text).length) next[key] = text
    else delete next[key]
  }
  return { style: copy(look.style) ?? undefined, props: next }
}

/** The look a new block of this kind has. */
export const freshLook = (type: string): BlockLook =>
  lookOf({ type, props: blockDefaults(type) } as AnyBlock)

/** What compares equal for two looks: a setting that was emptied is no setting. */
export function sameLook(a: BlockLook, b: BlockLook): boolean {
  const plain = (value: unknown): unknown => {
    if (!value || typeof value !== 'object') return value
    if (Array.isArray(value)) return value.map(plain)
    const kept = Object.entries(value)
      .map(([k, v]) => [k, plain(v)] as const)
      .filter(([, v]) => v !== undefined && v !== null && v !== '')
      .sort(([x], [y]) => (x < y ? -1 : 1))
    return kept.length ? Object.fromEntries(kept) : undefined
  }
  return JSON.stringify(plain({ ...a })) === JSON.stringify(plain({ ...b }))
}
