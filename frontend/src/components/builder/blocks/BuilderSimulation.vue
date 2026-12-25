<script setup lang="ts">
import { computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'

const props = defineProps<{ block: AnyBlock; preview: boolean }>()

// The panel writes `src`; `embed_src` is an older name a stored block may have.
const simAddress = computed(() => {
  const p = props.block.props as { src?: string; embed_src?: string }
  return p.src || p.embed_src || ''
})

const SIM_LABELS: Record<string, string> = {
  sim_electronics: 'Circuit Simulator (Falstad)',
  sim_physics: 'Physics Simulation (PhET)',
  sim_embedded: 'Embedded Simulator (Wokwi)',
  sim_signal: 'Signal Processing',
  sim_weather: 'Weather Simulation',
  sim_control: 'Control Systems (JSXGraph)',
}

const TYPE_ICON: Record<string, string> = {
  sim_electronics: 'electric_bolt',
  sim_physics: 'science',
  sim_embedded: 'memory',
  sim_signal: 'graphic_eq',
  sim_weather: 'cloud',
  sim_control: 'settings_input_component',
}
</script>

<template>
  <div
    class="flex h-full flex-col items-center justify-center gap-1 rounded-brand border border-b-border bg-b-surface p-6 text-center font-sans"
    :class="preview ? '' : 'rounded-t-none border-t-0'"
  >
    <AppIcon :icon="TYPE_ICON[block.type] ?? 'widgets'" size="28" class="mb-1 text-b-muted" />
    <p class="text-[13.5px] font-semibold text-b-ink">
      {{ SIM_LABELS[block.type] ?? block.type }}
    </p>
    <p v-if="simAddress" class="max-w-[320px] truncate font-mono text-[12px] text-b-muted">
      {{ simAddress }}
    </p>
    <p class="text-[12.5px] text-b-muted">Interactive in preview mode</p>
  </div>
</template>
