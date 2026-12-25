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
  return safeFile(props.src) ?? '' // Security model TH-61
})

// The name the file is saved under; the browser adds the ending. A dot or a
// slash from the label would be taken for part of a file name or a folder.
const saveAs = computed(
  () =>
    props.filename ||
    (props.label ?? '')
      .replace(/[\\/:*?"<>|.]+/g, ' ')
      .replace(/\s+/g, ' ')
      .trim() ||
    'download',
)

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
  if (props.bgOverride) s.backgroundColor = props.bgOverride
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
        class="flex flex-wrap items-center gap-x-4 gap-y-3 rounded-brand border border-b-border p-4"
        :class="!bgOverride ? 'bg-b-card' : ''"
      >
        <AppIcon icon="description" size="24" class="shrink-0 text-b-muted" />

        <div class="min-w-0 flex-1 basis-48">
          <p class="text-[15px] font-semibold text-b-ink wrap-anywhere">
            {{ label || 'Download' }}
          </p>
          <p v-if="description" class="mt-0.5 text-[13px] text-b-muted">{{ description }}</p>
          <p v-if="sizeHint" class="mt-0.5 font-mono text-[12px] text-b-muted">{{ sizeHint }}</p>
        </div>

        <a
          v-if="downloadHref"
          :href="downloadHref"
          :download="saveAs"
          class="btn btn-primary shrink-0"
        >
          <AppIcon icon="download" size="16" />
          Download
        </a>
        <span v-else class="btn shrink-0 cursor-not-allowed text-b-muted hover:bg-b-card">
          <AppIcon icon="download" size="16" />
          Download
        </span>
      </div>
    </div>
  </div>
</template>
