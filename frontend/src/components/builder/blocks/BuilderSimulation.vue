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
    class="flex flex-col items-center justify-center h-full gap-3 rounded-xl border border-gray-200 bg-gradient-to-br from-gray-50 to-gray-100 p-4"
    :class="preview ? '' : 'rounded-t-none border-t-0'"
  >
    <AppIcon :icon="TYPE_ICON[block.type] ?? 'widgets'" class="text-4xl text-gray-400" />
    <div class="text-center">
      <p class="text-xs font-semibold text-gray-700">{{ SIM_LABELS[block.type] ?? block.type }}</p>
      <p
        v-if="simAddress"
        class="text-[10px] text-gray-400 mt-0.5 font-mono truncate max-w-[180px]"
      >
        {{ simAddress }}
      </p>
      <p class="text-[10px] text-gray-400 mt-1">Interactive in preview mode</p>
    </div>
  </div>
</template>
