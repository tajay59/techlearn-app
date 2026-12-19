<script setup lang="ts">
import { computed } from 'vue'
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

const VARIANT_MAP: Record<string, { dot: string; pill: string; pillText: string; border: string }> = {
  note:      { dot: '#60a5fa', pill: '#dbeafe', pillText: '#1e40af', border: '#e5e7eb' },
  warning:   { dot: '#f59e0b', pill: '#fef3c7', pillText: '#92400e', border: '#e5e7eb' },
  tip:       { dot: '#34d399', pill: '#d1fae5', pillText: '#065f46', border: '#e5e7eb' },
  important: { dot: '#f87171', pill: '#fee2e2', pillText: '#991b1b', border: '#e5e7eb' },
}

function colors(v?: string) {
  return VARIANT_MAP[v ?? 'note'] ?? VARIANT_MAP.note
}

const cardBg  = computed(() => props.bgOverride ?? '#ffffff')
const titleBgStyle = computed(() => props.titleBg ? { backgroundColor: props.titleBg } : {})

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
        class="rounded-lg border overflow-hidden"
        :style="{ borderColor: colors(variant).border, backgroundColor: cardBg }"
      >
        <!-- Title bar: dot · badge · subtitle -->
        <div
          class="flex items-center gap-2 px-4 py-2.5 border-b"
          :style="{ borderBottomColor: colors(variant).border, ...titleBgStyle }"
        >
          <span
            class="w-1.5 h-1.5 rounded-full shrink-0"
            :style="{ backgroundColor: colors(variant).dot }"
          />
          <span
            class="text-[10px] font-bold tracking-widest uppercase px-2 py-0.5 rounded"
            :style="{ backgroundColor: colors(variant).pill, color: colors(variant).pillText }"
          >{{ badge || (variant ? variant.toUpperCase() : 'NOTE') }}</span>
          <span v-if="subtitle" class="text-xs text-gray-400">{{ subtitle }}</span>
        </div>

        <!-- Body -->
        <div class="px-4 py-3">
          <ViewerParagraph :text="body ?? ''" />
        </div>
      </div>
    </div>
  </div>
</template>
