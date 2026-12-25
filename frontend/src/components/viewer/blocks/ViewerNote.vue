<script setup lang="ts">
import { computed } from 'vue'
import { calloutLook } from '@/utils/calloutLook'
import ViewerParagraph from './ViewerParagraph.vue'

const props = defineProps<{
  variant?: string
  badge?: string
  subtitle?: string
  body?: string
  bgOverride?: string
  titleBg?: string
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
const titleBgStyle = computed(() => (props.titleBg ? { backgroundColor: props.titleBg } : {}))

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
        :style="{ backgroundColor: bgOverride || undefined }"
      >
        <!-- Title bar: dot, badge, subtitle -->
        <div
          class="flex flex-wrap items-center gap-x-2 gap-y-0.5 border-b border-b-border bg-b-surface px-4 py-2"
          :style="titleBgStyle"
        >
          <span class="size-2 shrink-0 rounded-full" :style="{ backgroundColor: look.accent }" />
          <span class="font-mono text-[12px] font-medium text-b-ink2">{{
            badge || (variant ? variant.toUpperCase() : 'NOTE')
          }}</span>
          <span v-if="subtitle" class="text-[13px] text-b-muted">{{ subtitle }}</span>
        </div>

        <!-- Body -->
        <div class="px-4 py-3.5 [--prose-size:1rem]">
          <ViewerParagraph :text="body ?? ''" />
        </div>
      </div>
    </div>
  </div>
</template>
