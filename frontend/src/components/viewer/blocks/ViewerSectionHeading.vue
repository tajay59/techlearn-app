<script setup lang="ts">
import { calmMotion } from '@/utils/calmMotion'
import { ref, computed, watch } from 'vue'
import { textTag } from '@/utils/safeTag'
import type { TextComponentConfig } from '@/types/blocks/textConfig'
import { usePageView } from '@/composables/usePageView'
import { textStyle } from '@/utils/textStyle'

const props = withDefaults(
  defineProps<{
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
  }>(),
  {
    // Vue turns an absent switch into "off"; these are on unless told otherwise,
    // as the settings show them.
    bgVideoAutoplay: true,
    bgVideoMuted: true,
    bgVideoLoop: true,
  },
)

const { screen, hides } = usePageView()
const numberHidden = computed(() => hides(props.numberConfig?.responsive))
const titleHidden = computed(() => hides(props.textConfig?.responsive))

const bgVideoEl = ref<HTMLVideoElement | null>(null)

const numberStyle = computed(() => ({
  color: 'var(--b-subtle)',
  fontSize: props.level === 'h3' ? '1.25rem' : '1.5rem',
  fontWeight: '500',
  lineHeight: '1.2',
  fontFamily: 'var(--font-mono)',
  flexShrink: '0',
  userSelect: 'none',
  ...textStyle(props.numberConfig, screen.value),
}))

const titleStyle = computed(() => ({
  fontSize: props.level === 'h3' ? '1.5rem' : '1.875rem',
  fontWeight: '600',
  letterSpacing: '-0.02em',
  lineHeight: '1.2',
  color: 'var(--b-ink)',
  ...textStyle(props.textConfig, screen.value),
}))

const numberText = computed(() => props.numberConfig?.content?.text ?? props.number ?? '01')
const titleText = computed(() => props.textConfig?.content?.text ?? props.text ?? '')
// Only text elements, whatever the stored value (Security model TH-64).
const numberTag = computed(() => textTag(props.numberConfig?.content?.semanticTag, 'span'))
const titleTag = computed(() =>
  textTag(props.textConfig?.content?.semanticTag ?? props.level, 'h2'),
)

const outerStyle = computed(() => ({
  margin:
    props.wrapperMargin ||
    props.wrapperMarginTop ||
    props.wrapperMarginRight ||
    props.wrapperMarginBottom ||
    props.wrapperMarginLeft
      ? props.wrapperMargin ||
        `${props.wrapperMarginTop || '0'} ${props.wrapperMarginRight || '0'} ${props.wrapperMarginBottom || '0'} ${props.wrapperMarginLeft || '0'}`
      : undefined,
}))

const shellStyle = computed(() => ({
  borderRadius: props.borderRadius || undefined,
  borderWidth: props.borderWidth || undefined,
  borderStyle: props.borderWidth ? (props.borderStyle ?? 'solid') : undefined,
  borderColor: props.borderWidth ? (props.borderColor ?? 'var(--b-ink)') : undefined,
}))

const bgLayerStyle = computed(() => {
  const padding =
    props.wrapperPadding ||
    props.wrapperPaddingTop ||
    props.wrapperPaddingRight ||
    props.wrapperPaddingBottom ||
    props.wrapperPaddingLeft
      ? props.wrapperPadding ||
        `${props.wrapperPaddingTop || '0'} ${props.wrapperPaddingRight || '0'} ${props.wrapperPaddingBottom || '0'} ${props.wrapperPaddingLeft || '0'}`
      : undefined

  const base: Record<string, string | undefined> = {
    borderRadius: props.borderRadius || undefined,
    padding: padding || undefined,
  }

  if (props.bgType === 'gradient' && props.bgGradient)
    return { ...base, background: props.bgGradient }
  if (props.bgType === 'solid') return { ...base, backgroundColor: props.bgOverride || undefined }
  if (props.bgType === 'image' || props.bgType === 'video') return base
  if (props.bgOverride) return { ...base, backgroundColor: props.bgOverride }
  if (props.bgGradient) return { ...base, background: props.bgGradient }
  return base
})

const showImageLayer = computed(
  () => (props.bgType === 'image' || !props.bgType) && !!props.bgImage,
)
const showVideoLayer = computed(() => props.bgType === 'video' && !!props.bgVideoAssetId)
const showOverlay = computed(
  () =>
    (showImageLayer.value || showVideoLayer.value) &&
    !!(props.overlayColor || props.overlayOpacity),
)

const contentStyle = computed(() => ({
  display: 'flex',
  alignItems: props.contentAlignItems || 'baseline',
  justifyContent: props.contentJustifyContent || undefined,
  flexWrap: (props.contentFlexWrap as any) || undefined,
  gap: props.contentGap || '1.25rem',
  minHeight: props.minHeight || undefined,
}))

const playVideo = computed(() => props.bgVideoAutoplay !== false && !calmMotion())

watch(
  bgVideoEl,
  v => {
    if (!v) return
    v.muted = props.bgVideoMuted !== false
    v.loop = props.bgVideoLoop !== false
    if (playVideo.value) v.play().catch(() => undefined)
  },
  { flush: 'post' },
)

watch(
  () => [props.bgVideoAutoplay, props.bgVideoMuted, props.bgVideoLoop],
  () => {
    const v = bgVideoEl.value
    if (!v) return
    v.muted = props.bgVideoMuted !== false
    v.loop = props.bgVideoLoop !== false
    if (playVideo.value) {
      v.play().catch(() => undefined)
    } else {
      v.pause()
    }
  },
)
</script>

<template>
  <!-- Outer: margin only -->
  <div v-if="!numberHidden || !titleHidden" :style="outerStyle">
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
            :autoplay="playVideo"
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
          :style="{
            backgroundColor: overlayColor ?? 'black',
            opacity: String(overlayOpacity ?? 0.4),
          }"
        />

        <!-- Content -->
        <div class="relative" :style="contentStyle">
          <component :is="numberTag" v-if="!numberHidden" :style="numberStyle">{{
            numberText
          }}</component>
          <component
            :is="titleTag"
            v-if="!titleHidden"
            :style="titleStyle"
            :aria-label="textConfig?.accessibility?.ariaLabel || undefined"
            >{{ titleText }}</component
          >
        </div>
      </div>
    </div>
  </div>
</template>
