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
  AAA: 'bg-green-100 text-green-700',
  AA: 'bg-amber-100 text-amber-700',
  fail: 'bg-red-100 text-red-600',
}

const ratioColor = computed(() => {
  const l = result.value.level
  if (!l) return 'text-gray-400'
  return l === 'AAA' ? 'text-green-600' : l === 'AA' ? 'text-amber-600' : 'text-red-500'
})
</script>

<template>
  <div class="rounded-lg border border-gray-200 p-3 space-y-2 bg-gray-50">
    <!-- Header row -->
    <div class="flex items-center justify-between">
      <span class="text-[10px] font-semibold text-gray-500 uppercase tracking-wider">Contrast</span>
      <span class="text-[10px] text-gray-400">{{ sourceLabel }}</span>
    </div>

    <!-- Ratio + badge -->
    <div class="flex items-center gap-2">
      <!-- Color preview swatch -->
      <div
        class="flex shrink-0 rounded overflow-hidden border border-gray-200"
        style="width: 36px; height: 22px"
      >
        <div class="flex-1" :style="{ background: result.background }" />
        <div class="flex-1" :style="{ background: textColor }" />
      </div>

      <span class="text-sm font-bold" :class="ratioColor">{{ ratioLabel }}</span>

      <span
        v-if="result.level"
        class="ml-auto text-[10px] font-bold px-1.5 py-0.5 rounded"
        :class="levelColor[result.level]"
        >{{ result.level }}</span
      >
      <span v-else class="ml-auto text-[10px] text-gray-400">unknown</span>
    </div>

    <!-- Manual override -->
    <div>
      <div class="text-[10px] text-gray-500 mb-1">Override background</div>
      <div class="flex items-center gap-2">
        <input
          :value="overrideBg || result.background"
          type="color"
          class="w-7 h-7 rounded cursor-pointer border border-gray-200 shrink-0"
          @input="overrideBg = ($event.target as HTMLInputElement).value"
        />
        <VTextField
          v-model="overrideBg"
          density="compact"
          variant="solo-inverted"
          flat
          hide-details
          class="flex-1 border rounded-xl border-neutral-300 overflow-hidden"
          placeholder="auto-detected"
        />
        <VBtn
          v-if="overrideBg"
          variant="plain"
          size="x-small"
          class="text-gray-400 shrink-0 px-0!"
          @click="overrideBg = ''"
          >Clear</VBtn
        >
      </div>
    </div>
  </div>
</template>
