<script setup lang="ts">
import { computed } from 'vue'
import { safeFile } from '@/utils/safeUrl'

const props = defineProps<{
  assetId?: string
  src?: string
  label?: string
  description?: string
  filename?: string
  sizeHint?: string
  bgOverride?: string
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

const downloadHref = computed(() => {
  if (props.assetId) return `/media/${props.assetId}?variant=original`
  return safeFile(props.src) ?? ''  // Security model TH-61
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
  if (props.bgOverride) s.backgroundColor = props.bgOverride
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
        class="flex items-center gap-4 p-4 rounded-xl border border-gray-200"
        :class="!bgOverride ? 'bg-gray-50' : ''"
      >
        <!-- Icon -->
        <div class="shrink-0 w-10 h-10 rounded-lg bg-white border border-gray-200 flex items-center justify-center shadow-sm">
          <AppIcon icon="download" size="22" class="text-gray-500" />
        </div>

        <!-- Text -->
        <div class="flex-1 min-w-0">
          <p class="font-medium text-gray-900 text-sm truncate">{{ label || 'Download' }}</p>
          <p v-if="description" class="text-xs text-gray-500 mt-0.5 truncate">{{ description }}</p>
          <p v-if="sizeHint" class="text-[11px] text-gray-400 mt-0.5">{{ sizeHint }}</p>
        </div>

        <!-- Button -->
        <a
          v-if="downloadHref"
          :href="downloadHref"
          :download="filename || true"
          class="shrink-0 inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-gray-900 text-white text-xs font-medium hover:bg-gray-700 transition-colors"
        >
          <AppIcon icon="download" size="14" />
          Download
        </a>
        <span
          v-else
          class="shrink-0 inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-gray-200 text-gray-400 text-xs font-medium cursor-not-allowed"
        >
          <AppIcon icon="download" size="14" />
          Download
        </span>
      </div>
    </div>
  </div>
</template>
