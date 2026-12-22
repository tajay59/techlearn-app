import { ref } from 'vue'
import { useBuilderStore } from '@/stores/builder'
import type { AnyBlock, BlockStyle } from '@/types/tutorial'

export function useBlockPanel(block: () => AnyBlock) {
  const builder = useBuilderStore()

  function styleVal(key: keyof BlockStyle): string {
    return (block().style?.[key] as string) ?? ''
  }
  function updateStyle(key: keyof BlockStyle, value: string) {
    builder.updateStyle(block().id, key, value)
  }
  function update(key: string, value: unknown) {
    builder.updateProp(block().id, key, value)
  }
  function prop<T = string>(key: string): T {
    return (block().props as Record<string, unknown>)[key] as T
  }

  // ── Linked spacing toggles ─────────────────────────────────────────────
  const borderRadiusLinked = ref(true)
  const paddingLinked = ref(true)
  const marginLinked = ref(true)

  function unlinkBorderRadius() {
    borderRadiusLinked.value = false
    const v = styleVal('borderRadius')
    if (v) {
      updateStyle('borderTopLeftRadius', v)
      updateStyle('borderTopRightRadius', v)
      updateStyle('borderBottomRightRadius', v)
      updateStyle('borderBottomLeftRadius', v)
      updateStyle('borderRadius', '')
    }
  }
  function linkBorderRadius() {
    borderRadiusLinked.value = true
    const v = styleVal('borderTopLeftRadius') || styleVal('borderRadius')
    updateStyle('borderTopLeftRadius', '')
    updateStyle('borderTopRightRadius', '')
    updateStyle('borderBottomRightRadius', '')
    updateStyle('borderBottomLeftRadius', '')
    updateStyle('borderRadius', v)
  }
  function unlinkPadding() {
    paddingLinked.value = false
    const v = styleVal('padding')
    if (v) {
      updateStyle('paddingTop', v)
      updateStyle('paddingRight', v)
      updateStyle('paddingBottom', v)
      updateStyle('paddingLeft', v)
      updateStyle('padding', '')
    }
  }
  function linkPadding() {
    paddingLinked.value = true
    const v = styleVal('paddingTop') || styleVal('padding')
    updateStyle('paddingTop', '')
    updateStyle('paddingRight', '')
    updateStyle('paddingBottom', '')
    updateStyle('paddingLeft', '')
    updateStyle('padding', v)
  }
  function unlinkMargin() {
    marginLinked.value = false
    const v = styleVal('margin')
    if (v) {
      updateStyle('marginTop', v)
      updateStyle('marginRight', v)
      updateStyle('marginBottom', v)
      updateStyle('marginLeft', v)
      updateStyle('margin', '')
    }
  }
  function linkMargin() {
    marginLinked.value = true
    const v = styleVal('marginTop') || styleVal('margin')
    updateStyle('marginTop', '')
    updateStyle('marginRight', '')
    updateStyle('marginBottom', '')
    updateStyle('marginLeft', '')
    updateStyle('margin', v)
  }

  // ── Raw JSON editor ────────────────────────────────────────────────────
  const showRawJson = ref(false)
  const rawJson = ref('')

  function openRawJson() {
    rawJson.value = JSON.stringify(block().props, null, 2)
    showRawJson.value = true
  }
  function applyRawJson() {
    try {
      const parsed = JSON.parse(rawJson.value)
      Object.entries(parsed).forEach(([k, v]) => builder.updateProp(block().id, k, v))
      showRawJson.value = false
    } catch {
      /* invalid JSON */
    }
  }

  return {
    styleVal,
    updateStyle,
    update,
    prop,
    borderRadiusLinked,
    paddingLinked,
    marginLinked,
    unlinkBorderRadius,
    linkBorderRadius,
    unlinkPadding,
    linkPadding,
    unlinkMargin,
    linkMargin,
    showRawJson,
    rawJson,
    openRawJson,
    applyRawJson,
  }
}

export const FONT_OPTIONS = [
  { label: 'Inherit', value: '' },
  { label: 'Aleo', value: 'Aleo, serif' },
  { label: 'Alex Brush', value: "'Alex Brush', cursive" },
  { label: 'Almendra', value: 'Almendra, serif' },
  { label: 'Anton', value: 'Anton, sans-serif' },
  { label: 'Arvo', value: 'Arvo, serif' },
  { label: 'Barlow', value: 'Barlow, sans-serif' },
  { label: 'Baskervville', value: 'Baskervville, serif' },
  { label: 'Bebas Neue', value: "'Bebas Neue', sans-serif" },
  { label: 'Cabin', value: 'Cabin, sans-serif' },
  { label: 'Calistoga', value: 'Calistoga, sans-serif' },
  { label: 'Caveat', value: 'Caveat, cursive' },
  { label: 'Comfortaa', value: 'Comfortaa, sans-serif' },
  { label: 'Courier New', value: "'Courier New', monospace" },
  { label: 'Crimson Pro', value: "'Crimson Pro', serif" },
  { label: 'Dancing Script', value: "'Dancing Script', cursive" },
  { label: 'DM Sans', value: "'DM Sans', sans-serif" },
  { label: 'EB Garamond', value: "'EB Garamond', serif" },
  { label: 'Elsie', value: 'Elsie, serif' },
  { label: 'Exo', value: 'Exo, sans-serif' },
  { label: 'Fira Code', value: "'Fira Code', monospace" },
  { label: 'Fraunces', value: 'Fraunces, serif' },
  { label: 'Geist', value: 'Geist, sans-serif' },
  { label: 'Georgia', value: 'Georgia, serif' },
  { label: 'Great Vibes', value: "'Great Vibes', cursive" },
  { label: 'Hind', value: 'Hind, sans-serif' },
  { label: 'IBM Plex Sans', value: "'IBM Plex Sans', sans-serif" },
  { label: 'Inter', value: 'Inter, sans-serif' },
  { label: 'JetBrains Mono', value: "'JetBrains Mono', monospace" },
  { label: 'Jim Nightshade', value: "'Jim Nightshade', cursive" },
  { label: 'Jost', value: 'Jost, sans-serif' },
  { label: 'Lato', value: 'Lato, sans-serif' },
  { label: 'Libre Baskerville', value: "'Libre Baskerville', serif" },
  { label: 'Libre Caslon Display', value: "'Libre Caslon Display', serif" },
  { label: 'Libre Caslon Text', value: "'Libre Caslon Text', serif" },
  { label: 'Libre Franklin', value: "'Libre Franklin', sans-serif" },
  { label: 'Lora', value: 'Lora, serif' },
  { label: 'MedievalSharp', value: 'MedievalSharp, serif' },
  { label: 'Merriweather', value: 'Merriweather, serif' },
  { label: 'Montserrat', value: 'Montserrat, sans-serif' },
  { label: 'Mulish', value: 'Mulish, sans-serif' },
  { label: 'Nunito', value: 'Nunito, sans-serif' },
  { label: 'Open Sans', value: "'Open Sans', sans-serif" },
  { label: 'Orbitron', value: 'Orbitron, sans-serif' },
  { label: 'Pacifico', value: 'Pacifico, cursive' },
  { label: 'Patrick Hand', value: "'Patrick Hand', cursive" },
  { label: 'Pirata One', value: "'Pirata One', serif" },
  { label: 'Playfair Display', value: "'Playfair Display', serif" },
  { label: 'Plus Jakarta Sans', value: "'Plus Jakarta Sans', sans-serif" },
  { label: 'Poppins', value: 'Poppins, sans-serif' },
  { label: 'Public Sans', value: "'Public Sans', sans-serif" },
  { label: 'Questrial', value: 'Questrial, sans-serif' },
  { label: 'Raleway', value: 'Raleway, sans-serif' },
  { label: 'Roboto', value: 'Roboto, sans-serif' },
  { label: 'Roboto Slab', value: "'Roboto Slab', serif" },
  { label: 'Rokkitt', value: 'Rokkitt, serif' },
  { label: 'Rubik', value: 'Rubik, sans-serif' },
  { label: 'Saira', value: 'Saira, sans-serif' },
  { label: 'Source Code Pro', value: "'Source Code Pro', monospace" },
  { label: 'Source Sans 3', value: "'Source Sans 3', sans-serif" },
  { label: 'Source Serif 4', value: "'Source Serif 4', serif" },
  { label: 'Space Grotesk', value: "'Space Grotesk', sans-serif" },
  { label: 'Ubuntu Mono', value: "'Ubuntu Mono', monospace" },
  { label: 'UnifrakturCook', value: 'UnifrakturCook, cursive' },
  { label: 'Vollkorn', value: 'Vollkorn, serif' },
  { label: 'Zilla Slab', value: "'Zilla Slab', serif" },
]

export const WEIGHT_OPTIONS = [
  { label: 'Inherit', value: '' },
  { label: 'Thin (100)', value: '100' },
  { label: 'Light (300)', value: '300' },
  { label: 'Regular (400)', value: '400' },
  { label: 'Medium (500)', value: '500' },
  { label: 'SemiBold (600)', value: '600' },
  { label: 'Bold (700)', value: '700' },
  { label: 'ExtraBold (800)', value: '800' },
  { label: 'Black (900)', value: '900' },
]
