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
