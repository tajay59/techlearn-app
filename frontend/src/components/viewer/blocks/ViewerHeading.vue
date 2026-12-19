<script setup lang="ts">
import { computed } from 'vue'
import { textTag } from '@/utils/safeTag'
import type { TextComponentConfig } from '@/types/blocks/textConfig'
import { resolveResponsive } from '@/types/blocks/textConfig'

const props = defineProps<{
  text?: string
  level?: string
  textConfig?: TextComponentConfig
  borderWidth?: string
  borderStyle?: string
  borderColor?: string
  borderRadius?: string
  wrapperPadding?: string
  wrapperPaddingTop?: string
  wrapperPaddingRight?: string
  wrapperPaddingBottom?: string
  wrapperPaddingLeft?: string
  wrapperMargin?: string
  wrapperMarginTop?: string
  wrapperMarginRight?: string
  wrapperMarginBottom?: string
  wrapperMarginLeft?: string
  bgOverride?: string
}>()

function buildTextStyle(config: TextComponentConfig | undefined): Record<string, string> {
  if (!config) return {}
  const out: Record<string, string | undefined> = {}
  const { typography: t, layout: l, appearance: a, content: c } = config
  if (t) {
    if (t.fontFamily)     out.fontFamily     = t.fontFamily
    if (t.fontWeight)     out.fontWeight     = t.fontWeight
    if (t.color)          out.color          = t.color
    if (t.fontStyle)      out.fontStyle      = t.fontStyle
    if (t.textDecoration) out.textDecoration = t.textDecoration
    const fontSize      = resolveResponsive(t.fontSize,      'desktop')
    const lineHeight    = resolveResponsive(t.lineHeight,    'desktop')
    const letterSpacing = resolveResponsive(t.letterSpacing, 'desktop')
    const alignment     = resolveResponsive(t.alignment,     'desktop')
    if (fontSize)      out.fontSize      = fontSize
    if (lineHeight)    out.lineHeight    = lineHeight
    if (letterSpacing) out.letterSpacing = letterSpacing
    if (alignment)     out.textAlign     = alignment
    if (t.textShadow) {
      const s = t.textShadow
      out.textShadow = `${s.x}px ${s.y}px ${s.blur}px ${s.color}`
    }
    if (t.textStroke) {
      out['-webkit-text-stroke'] = `${t.textStroke.width} ${t.textStroke.color}`
    }
    if (t.variableFontAxes && Object.keys(t.variableFontAxes).length) {
      out.fontVariationSettings = Object.entries(t.variableFontAxes)
        .map(([axis, val]) => `"${axis}" ${val}`)
        .join(', ')
    }
  }
  if (c) {
    if (c.textTransform) out.textTransform = c.textTransform
    if (c.maxWidth)      out.maxWidth      = c.maxWidth
  }
  if (l) {
    const margin  = resolveResponsive(l.margin,  'desktop')
    const padding = resolveResponsive(l.padding, 'desktop')
    const width   = resolveResponsive(l.width,   'desktop')
    if (margin)  out.margin  = margin
    else {
      if (l.marginTop)    out.marginTop    = l.marginTop
      if (l.marginRight)  out.marginRight  = l.marginRight
      if (l.marginBottom) out.marginBottom = l.marginBottom
      if (l.marginLeft)   out.marginLeft   = l.marginLeft
    }
    if (padding) out.padding = padding
    else {
      if (l.paddingTop)    out.paddingTop    = l.paddingTop
      if (l.paddingRight)  out.paddingRight  = l.paddingRight
      if (l.paddingBottom) out.paddingBottom = l.paddingBottom
      if (l.paddingLeft)   out.paddingLeft   = l.paddingLeft
    }
    if (width) out.width = width
  }
  if (a) {
    if (a.background)            out.background   = a.background
    if (a.borderWidth)           out.borderWidth  = a.borderWidth
    if (a.borderStyle)           out.borderStyle  = a.borderStyle
    if (a.borderColor)           out.borderColor  = a.borderColor
    if (a.borderRadius)          out.borderRadius = a.borderRadius
    if (a.opacity !== undefined) out.opacity      = String(a.opacity)
    if (a.blendMode)             out.mixBlendMode = a.blendMode
  }
  return Object.fromEntries(Object.entries(out).filter(([, v]) => v !== undefined)) as Record<string, string>
}

const DEFAULT_FONT_SIZE: Record<string, string> = {
  h1: '2.25rem', h2: '1.875rem', h3: '1.5rem',
  h4: '1.25rem', h5: '1.125rem', h6: '1rem',
}

// Only text elements, whatever the stored value (Security model TH-64).
const headingTag = computed(() =>
  textTag(props.textConfig?.content?.semanticTag ?? props.level, 'h2')
)

const headingStyle = computed(() => ({
  fontWeight: '700',
  lineHeight: '1.25',
  color: '#111827',
  fontSize: DEFAULT_FONT_SIZE[props.level || 'h2'] ?? '1.875rem',
  ...buildTextStyle(props.textConfig),
}))

const headingText = computed(() =>
  props.textConfig?.content?.text ?? props.text ?? ''
)

const outerStyle = computed(() => ({
  margin: props.wrapperMargin || props.wrapperMarginTop || props.wrapperMarginRight || props.wrapperMarginBottom || props.wrapperMarginLeft
    ? (props.wrapperMargin || `${props.wrapperMarginTop || '0'} ${props.wrapperMarginRight || '0'} ${props.wrapperMarginBottom || '0'} ${props.wrapperMarginLeft || '0'}`)
    : undefined,
}))

const innerStyle = computed(() => {
  const padding = props.wrapperPadding || props.wrapperPaddingTop || props.wrapperPaddingRight || props.wrapperPaddingBottom || props.wrapperPaddingLeft
    ? (props.wrapperPadding || `${props.wrapperPaddingTop || '0'} ${props.wrapperPaddingRight || '0'} ${props.wrapperPaddingBottom || '0'} ${props.wrapperPaddingLeft || '0'}`)
    : undefined

  return {
    backgroundColor: props.bgOverride || undefined,
    padding:         padding || undefined,
    borderRadius:    props.borderRadius || undefined,
    borderWidth:     props.borderWidth  || undefined,
    borderStyle:     props.borderWidth  ? (props.borderStyle ?? 'solid') : undefined,
    borderColor:     props.borderWidth  ? (props.borderColor ?? '#000000') : undefined,
  }
})
</script>

<template>
  <div :style="outerStyle">
    <div :style="innerStyle">
      <component :is="headingTag" :style="headingStyle">{{ headingText }}</component>
    </div>
  </div>
</template>
