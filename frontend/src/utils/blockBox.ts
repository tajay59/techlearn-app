import type { AnyBlock } from '@/types/tutorial'

/** Blocks that paint the background colour on a part of their own (bgOverride). */
const OWN_COLOUR = new Set([
  'callout',
  'carousel',
  'download',
  'heading',
  'html_embed',
  'image',
  'math_equation',
  'mermaid',
  'note',
  'paragraph',
  'pdf_viewer',
  'poll',
  'section_heading',
  'table',
  'video',
])
/** Blocks that are a card, or cards: the background is the card's. */
const CARDS = new Set([
  'comparison_table',
  'flashcard_deck',
  'mqtt_chart',
  'mqtt_gauge',
  'mqtt_value',
  'procedure',
  'quiz',
  'sensor_feed',
  'tabs',
  'timeline',
])

const COLOUR = /^(#[0-9a-f]{3,8}|[a-z]+|(rgb|hsl)a?\([\d\s.,%/]+\))$/i

/** The box around any block but the hero, as the Container tab sets it
 *  (PanelContainerStyle.vue). The reader's page and the builder both use it. */
export function blockBox(block: AnyBlock): Record<string, string> {
  const props = block.props as Record<string, unknown>
  const box = Object.fromEntries(
    Object.entries(block.style ?? {}).filter(([, v]) => v != null && v !== ''),
  ) as Record<string, string>

  const colour = box.backgroundColor
  if (OWN_COLOUR.has(block.type)) delete box.backgroundColor
  if (CARDS.has(block.type) && (colour || box.backgroundImage))
    box['--b-card'] = box.backgroundImage ? 'transparent' : colour

  // The overlay is one more layer, over the picture and under the block
  const over = String(props._overlayColor || 'black')
  const strength = Number(props._overlayOpacity ?? 0.4)
  if (
    box.backgroundImage &&
    props._bgType === 'image' &&
    (props._overlayColor || props._overlayOpacity) &&
    COLOUR.test(over)
  ) {
    const layer = `color-mix(in srgb, ${over} ${Math.round(strength * 100)}%, transparent)`
    box.backgroundImage = `linear-gradient(${layer}, ${layer}), ${box.backgroundImage}`
  }
  return box
}
