<script setup lang="ts">
import { computed } from 'vue'
import type { ContrastResult } from '@/utils/accessibilityChecks'
import { parseRgb, type WcagLevel } from '@/utils/wcagContrast'

const props = defineProps<{ textColor: string; result: ContrastResult }>()
/** The background to measure against, if the author names one. */
const overrideBg = defineModel<string>({ required: true })

const ratioLabel = computed(() =>
  props.result.ratio == null ? '?' : `${props.result.ratio.toFixed(2)}:1`,
)

const SOURCES: Record<ContrastResult['source'], string> = {
  manual: 'On the background you chose below.',
  text: 'On the text’s own background.',
  block: 'On the block’s background.',
  picture: 'On the picture.',
  page: 'On the white page.',
}
const sourceLabel = computed(() => {
  const { ratio, source, worst } = props.result
  if (ratio != null)
    return SOURCES[source] + (worst ? ' At the place where it is hardest to read.' : '')
  return source === 'picture'
    ? 'Nobody can tell on a picture alone. Add an overlay, or choose the colour behind the text below.'
    : 'This colour can’t be measured. Choose a colour below, or check it by eye.'
})

const levelColor: Record<WcagLevel, string> = {
  AAA: 'bg-st-success-tint text-st-success',
  AA: 'bg-st-warning-tint text-st-warning',
  fail: 'bg-st-danger-tint text-st-danger',
}

const ratioColor = computed(() => {
  const l = props.result.level
  if (!l) return 'text-b-muted'
  return l === 'AAA' ? 'text-st-success' : l === 'AA' ? 'text-st-warning' : 'text-st-danger'
})
</script>

<template>
  <div>
    <div class="flex items-center gap-2.5">
      <span class="insp-name mr-auto">Contrast</span>
      <span
        class="flex h-5 w-9 shrink-0 overflow-hidden rounded-chip border border-b-border"
        aria-hidden="true"
      >
        <span class="flex-1" :style="{ background: result.background }" />
        <span class="flex-1" :style="{ background: textColor }" />
      </span>
      <span class="font-mono text-[14px] font-medium" :class="ratioColor">{{ ratioLabel }}</span>
      <span
        v-if="result.level"
        class="rounded-chip px-1.5 py-0.5 font-mono text-[12px] font-medium"
        :class="levelColor[result.level]"
        >{{ result.level }}</span
      >
      <span v-else class="text-[12.5px] text-b-muted">unknown</span>
    </div>
    <div class="insp-hint">{{ sourceLabel }}</div>
    <div class="mt-3 flex items-center justify-between">
      <span class="insp-label">Override background</span>
      <button v-if="overrideBg" type="button" class="insp-action" @click="overrideBg = ''">
        Clear
      </button>
    </div>
    <div class="flex items-center gap-2">
      <VTextField
        v-model="overrideBg"
        aria-label="Override background"
        placeholder="auto-detected"
        class="font-mono"
      />
      <input
        aria-label="Override background, picker"
        :value="parseRgb(overrideBg) ? overrideBg : result.background"
        type="color"
        class="insp-swatch"
        @input="overrideBg = ($event.target as HTMLInputElement).value"
      />
    </div>
  </div>
</template>
