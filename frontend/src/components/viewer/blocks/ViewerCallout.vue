<script setup lang="ts">
import { computed } from 'vue'
import ViewerParagraph from './ViewerParagraph.vue'

const props = defineProps<{
  variant?: string
  header?: string
  body?: string
  bgOverride?: string
  accentSide?: string
  accentWidth?: string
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
  borderWidth?: string
  borderStyle?: string
  borderColor?: string
  borderRadius?: string
}>()

const VARIANT_BG: Record<string, string> = {
  note:      '#eff6ff',
  warning:   '#fffbeb',
  tip:       '#f0fdf4',
  important: '#fef2f2',
}

const VARIANT_ACCENT: Record<string, string> = {
  note:      '#60a5fa',
  warning:   '#f59e0b',
  tip:       '#34d399',
  important: '#f87171',
}

const calloutBg = computed(() =>
  props.bgOverride || VARIANT_BG[props.variant ?? 'note'] || '#eff6ff'
)

// By default a callout is outlined all round: a thick bar down one side of a
// rounded box is a generic look the design system doesn't use. An author who
// chose a side in the panel still gets their bar, and so does a callout saved
// with only a width: the panel used to show Left without storing it.
const accentStyle = computed(() => {
  const color = VARIANT_ACCENT[props.variant ?? 'note'] || '#60a5fa'
  const side = props.accentSide ?? (props.accentWidth ? 'left' : '')
  if (!side) return { border: `1px solid ${color}` }
  const width = props.accentWidth || '4px'
  return { [`border-${side}`]: `${width} solid ${color}` }
})

const outerStyle = computed(() => {
  const s: Record<string, string> = {}
  if (props.wrapperMarginTop)    s.marginTop    = props.wrapperMarginTop
  if (props.wrapperMarginRight)  s.marginRight  = props.wrapperMarginRight
  if (props.wrapperMarginBottom) s.marginBottom = props.wrapperMarginBottom
  if (props.wrapperMarginLeft)   s.marginLeft   = props.wrapperMarginLeft
  if (props.wrapperMargin && !Object.keys(s).length) s.margin = props.wrapperMargin
  return s
})

const shellStyle = computed(() => {
  const s: Record<string, string> = {}
  if (props.borderWidth) {
    s.borderWidth = props.borderWidth
    s.borderStyle = props.borderStyle || 'solid'
    if (props.borderColor) s.borderColor = props.borderColor
  }
  if (props.borderRadius) s.borderRadius = props.borderRadius
  if (props.wrapperPaddingTop)    s.paddingTop    = props.wrapperPaddingTop
  if (props.wrapperPaddingRight)  s.paddingRight  = props.wrapperPaddingRight
  if (props.wrapperPaddingBottom) s.paddingBottom = props.wrapperPaddingBottom
  if (props.wrapperPaddingLeft)   s.paddingLeft   = props.wrapperPaddingLeft
  if (props.wrapperPadding && !s.paddingTop) s.padding = props.wrapperPadding
  return s
})
</script>

<template>
  <div :style="outerStyle">
    <div :style="shellStyle">
      <div
        class="rounded-xl px-5 py-4"
        :style="{ backgroundColor: calloutBg, ...accentStyle }"
      >
        <span
          class="inline-block text-[11px] font-bold tracking-widest uppercase px-2.5 py-0.5 rounded-full mb-2.5"
          :class="{
            'bg-blue-200 text-blue-800':   !variant || variant === 'note',
            'bg-amber-200 text-amber-800':  variant === 'warning',
            'bg-green-200 text-green-800':  variant === 'tip',
            'bg-red-200 text-red-800':      variant === 'important',
          }"
        >{{ header || (variant ? variant.toUpperCase() : 'NOTE') }}</span>
        <ViewerParagraph :text="body ?? ''" />
      </div>
    </div>
  </div>
</template>
