<script setup lang="ts">
import { computed } from 'vue'
import { calloutLook } from '@/utils/calloutLook'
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

const look = computed(() => calloutLook(props.variant))

// By default a callout is outlined all round: a thick bar down one side of a
// rounded box is a generic look the design system doesn't use. An author who
// chose a side in the panel still gets their bar, and so does a callout saved
// with only a width: the panel used to show Left without storing it.
const accentStyle = computed(() => {
  const side = props.accentSide ?? (props.accentWidth ? 'left' : '')
  if (!side) return {}
  const width = props.accentWidth || '4px'
  return { [`border-${side}`]: `${width} solid ${look.value.accent}` }
})

const outerStyle = computed(() => {
  const s: Record<string, string> = {}
  if (props.wrapperMarginTop) s.marginTop = props.wrapperMarginTop
  if (props.wrapperMarginRight) s.marginRight = props.wrapperMarginRight
  if (props.wrapperMarginBottom) s.marginBottom = props.wrapperMarginBottom
  if (props.wrapperMarginLeft) s.marginLeft = props.wrapperMarginLeft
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
  if (props.wrapperPaddingTop) s.paddingTop = props.wrapperPaddingTop
  if (props.wrapperPaddingRight) s.paddingRight = props.wrapperPaddingRight
  if (props.wrapperPaddingBottom) s.paddingBottom = props.wrapperPaddingBottom
  if (props.wrapperPaddingLeft) s.paddingLeft = props.wrapperPaddingLeft
  if (props.wrapperPadding && !s.paddingTop) s.padding = props.wrapperPadding
  return s
})
</script>

<template>
  <div :style="outerStyle">
    <div :style="shellStyle">
      <div
        class="overflow-hidden rounded-brand border border-b-border bg-b-card"
        :style="{ backgroundColor: bgOverride || undefined, ...accentStyle }"
      >
        <p
          class="flex items-center gap-2 px-4 py-2 font-mono text-[12px] font-medium text-b-ink2"
          :style="{ backgroundColor: look.tint }"
        >
          <span class="size-2 shrink-0 rounded-full" :style="{ backgroundColor: look.accent }" />
          {{ header || (variant ? variant.toUpperCase() : 'NOTE') }}
        </p>
        <div class="px-4 py-3.5 [--prose-size:1rem]">
          <ViewerParagraph :text="body ?? ''" />
        </div>
      </div>
    </div>
  </div>
</template>
