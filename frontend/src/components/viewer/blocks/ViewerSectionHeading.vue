<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { textTag } from '@/utils/safeTag'
import type { TextComponentConfig } from '@/types/blocks/textConfig'
import { resolveResponsive } from '@/types/blocks/textConfig'

const props = defineProps<{
  number?: string
  text?: string
  level?: string
  numberConfig?: TextComponentConfig
  textConfig?: TextComponentConfig
  bgType?: string
  bgGradient?: string
  bgImage?: string
  bgFit?: string
  bgImageAnimation?: string
  bgVideoAssetId?: string
  bgVideoPosterAssetId?: string
  bgVideoAutoplay?: boolean
  bgVideoMuted?: boolean
  bgVideoLoop?: boolean
  overlayColor?: string
  overlayOpacity?: number
  contentAlignment?: string
  minHeight?: string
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
  contentJustifyContent?: string
  contentAlignItems?: string
  contentFlexWrap?: string
  contentGap?: string
  bgOverride?: string
}>()

const bgVideoEl = ref<HTMLVideoElement | null>(null)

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

const numberStyle = computed(() => ({
  color: 'var(--brand-primary)',
  // 0.6 keeps the number at 3:1 on white (large text); 0.3 was 1.8:1.
  opacity: '0.6',
  fontSize: '2.25rem',
  fontWeight: '700',
  fontFamily: 'ui-monospace, monospace',
  flexShrink: '0',
  userSelect: 'none',
  ...buildTextStyle(props.numberConfig),
}))

const titleStyle = computed(() => ({
  fontSize: props.level === 'h3' ? '1.5rem' : '1.875rem',
  fontWeight: '700',
  lineHeight: '1.25',
  color: '#111827',
  ...buildTextStyle(props.textConfig),
}))

const numberText = computed(() => props.numberConfig?.content?.text ?? props.number ?? '01')
const titleText  = computed(() => props.textConfig?.content?.text  ?? props.text  ?? '')
// Only text elements, whatever the stored value (Security model TH-64).
const numberTag  = computed(() => textTag(props.numberConfig?.content?.semanticTag, 'span'))
const titleTag   = computed(() => textTag(props.textConfig?.content?.semanticTag ?? props.level, 'h2'))

const outerStyle = computed(() => ({
  margin: props.wrapperMargin || props.wrapperMarginTop || props.wrapperMarginRight || props.wrapperMarginBottom || props.wrapperMarginLeft
    ? (props.wrapperMargin || `${props.wrapperMarginTop || '0'} ${props.wrapperMarginRight || '0'} ${props.wrapperMarginBottom || '0'} ${props.wrapperMarginLeft || '0'}`)
    : undefined,
}))

const shellStyle = computed(() => ({
  borderRadius: props.borderRadius || undefined,
  borderWidth:  props.borderWidth  || undefined,
  borderStyle:  props.borderWidth  ? (props.borderStyle ?? 'solid') : undefined,
  borderColor:  props.borderWidth  ? (props.borderColor ?? '#000000') : undefined,
}))

const bgLayerStyle = computed(() => {
  const padding = props.wrapperPadding || props.wrapperPaddingTop || props.wrapperPaddingRight || props.wrapperPaddingBottom || props.wrapperPaddingLeft
    ? (props.wrapperPadding || `${props.wrapperPaddingTop || '0'} ${props.wrapperPaddingRight || '0'} ${props.wrapperPaddingBottom || '0'} ${props.wrapperPaddingLeft || '0'}`)
    : undefined

  const base: Record<string, string | undefined> = {
    borderRadius: props.borderRadius || undefined,
    padding:      padding || undefined,
  }

  if (props.bgType === 'gradient' && props.bgGradient)
    return { ...base, background: props.bgGradient }
  if (props.bgType === 'solid')
    return { ...base, backgroundColor: props.bgOverride || undefined }
  if (props.bgType === 'image' || props.bgType === 'video')
    return base
  if (props.bgOverride)
    return { ...base, backgroundColor: props.bgOverride }
  if (props.bgGradient)
    return { ...base, background: props.bgGradient }
  return base
})

const showImageLayer = computed(() =>
  (props.bgType === 'image' || !props.bgType) && !!props.bgImage
)
const showVideoLayer = computed(() =>
  props.bgType === 'video' && !!props.bgVideoAssetId
)
const showOverlay = computed(() =>
  (showImageLayer.value || showVideoLayer.value) && !!(props.overlayColor || props.overlayOpacity)
)

const contentStyle = computed(() => ({
  display:        'flex',
  alignItems:     props.contentAlignItems     || 'baseline',
  justifyContent: props.contentJustifyContent || undefined,
  flexWrap:       (props.contentFlexWrap as any) || undefined,
  gap:            props.contentGap            || '1.25rem',
  minHeight:      props.minHeight             || undefined,
}))

watch(bgVideoEl, (v) => {
  if (!v) return
  v.muted = props.bgVideoMuted !== false
  v.loop  = props.bgVideoLoop  !== false
  if (props.bgVideoAutoplay !== false) v.play().catch(() => undefined)
}, { flush: 'post' })

watch(() => [props.bgVideoAutoplay, props.bgVideoMuted, props.bgVideoLoop], () => {
  const v = bgVideoEl.value
  if (!v) return
  v.muted = props.bgVideoMuted !== false
  v.loop  = props.bgVideoLoop  !== false
  if (props.bgVideoAutoplay !== false) {
    v.play().catch(() => undefined)
  } else {
    v.pause()
  }
})
</script>

<template>
  <!-- Outer: margin only -->
  <div :style="outerStyle">
    <!-- Border + border-radius shell -->
    <div class="relative isolate" :style="shellStyle">
      <!-- Background + overflow clip + padding -->
      <div class="relative overflow-hidden" :style="bgLayerStyle">

        <!-- Image background layer -->
        <div
          v-if="showImageLayer"
          class="absolute inset-0"
          :style="{
            backgroundImage: `url(${bgImage})`,
            backgroundSize: bgFit ?? 'cover',
            backgroundPosition: 'center',
            backgroundRepeat: 'no-repeat',
          }"
        />

        <!-- Video background layer -->
        <template v-if="showVideoLayer">
          <video
            ref="bgVideoEl"
            class="absolute inset-0 w-full h-full object-cover"
            :autoplay="bgVideoAutoplay !== false"
            :muted.prop="bgVideoMuted !== false"
            :loop="bgVideoLoop !== false"
            playsinline
            :poster="bgVideoPosterAssetId ? `/media/${bgVideoPosterAssetId}` : undefined"
          >
            <source :src="`/media/${bgVideoAssetId}`" type="video/mp4" />
          </video>
        </template>

        <!-- Overlay -->
        <div
          v-if="showOverlay"
          class="absolute inset-0"
          :style="{ backgroundColor: overlayColor ?? '#000000', opacity: String(overlayOpacity ?? 0.4) }"
        />

        <!-- Content -->
        <div class="relative" :style="contentStyle">
          <component :is="numberTag" :style="numberStyle">{{ numberText }}</component>
          <component :is="titleTag"  :style="titleStyle">{{ titleText }}</component>
        </div>

      </div>
    </div>
  </div>
</template>
