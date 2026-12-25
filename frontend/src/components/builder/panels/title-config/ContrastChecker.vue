<script setup lang="ts">
import { ref, computed } from 'vue'
import type { HeroProps } from '@/types/blocks/hero'
import { resolveTextContrast } from '@/utils/accessibilityChecks'
import type { WcagLevel } from '@/utils/wcagContrast'

const props = defineProps<{
  textColor: string
  heroProps?: HeroProps
  elementBg?: string
  isLargeText?: boolean
}>()

const overrideBg = ref('')

const result = computed(() =>
  resolveTextContrast(
    props.textColor,
    props.heroProps,
    props.elementBg,
    overrideBg.value || undefined,
    props.isLargeText,
  ),
)

const ratioLabel = computed(() => {
  if (result.value.ratio == null) return '?'
  const prefix = result.value.approximate ? '~' : ''
  return `${prefix}${result.value.ratio.toFixed(2)}:1`
})

const sourceLabel = computed(() => {
  if (overrideBg.value) return 'manual'
  if (result.value.source === 'element') return 'element bg'
  if (result.value.source === 'hero') return `hero ${props.heroProps?.bgType ?? ''}`
  return 'fallback'
})

const levelColor: Record<WcagLevel, string> = {
  AAA: 'bg-st-success-tint text-st-success',
  AA: 'bg-st-warning-tint text-st-warning',
  fail: 'bg-st-danger-tint text-st-danger',
}

const ratioColor = computed(() => {
  const l = result.value.level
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
        :value="overrideBg || result.background"
        type="color"
        class="insp-swatch"
        @input="overrideBg = ($event.target as HTMLInputElement).value"
      />
    </div>
  </div>
</template>
