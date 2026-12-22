<script setup lang="ts">
import { computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'

const props = defineProps<{ block: AnyBlock; preview: boolean }>()
const p = computed(() => props.block.props as Record<string, any>)

const chartTypeLabel = computed(() => {
  const t = p.value.chartType ?? 'line'
  return t.charAt(0).toUpperCase() + t.slice(1)
})

const resolvedTopics = computed<{ topic: string; label?: string; color?: string }[]>(() =>
  Array.isArray(p.value.topics) && p.value.topics.length
    ? p.value.topics
    : p.value.topic
      ? [{ topic: p.value.topic }]
      : [],
)

const topicLabel = computed(() =>
  resolvedTopics.value.length > 1
    ? `${resolvedTopics.value.length} series`
    : (resolvedTopics.value[0]?.topic ?? '—'),
)

const seriesColor = computed(() =>
  resolvedTopics.value.length === 1
    ? (resolvedTopics.value[0].color ?? p.value.seriesColor ?? '#3b82f6')
    : '#3b82f6',
)
</script>

<template>
  <div class="flex flex-col h-full p-3 gap-2">
    <!-- Header -->
    <div class="flex items-center gap-2 shrink-0">
      <AppIcon icon="show_chart" class="text-[16px]" :style="{ color: seriesColor }" />
      <span class="text-xs font-semibold text-gray-700">{{ chartTypeLabel }} Chart</span>
      <span
        class="ml-auto text-[10px] font-mono px-1.5 py-0.5 rounded bg-gray-100 text-gray-500 truncate max-w-30"
      >
        {{ topicLabel }}
      </span>
    </div>

    <!-- Sparkline preview -->
    <div class="flex-1 rounded-lg bg-gray-50 border border-gray-200 relative overflow-hidden">
      <svg class="w-full h-full" viewBox="0 0 200 80" preserveAspectRatio="none">
        <polyline
          points="0,70 30,50 60,55 90,30 120,40 150,20 200,35"
          fill="none"
          :stroke="seriesColor"
          stroke-width="2"
          opacity="0.5"
        />
      </svg>
      <div class="absolute inset-0 flex items-center justify-center">
        <span class="text-[10px] text-gray-300">live data in preview</span>
      </div>
    </div>

    <!-- Footer info -->
    <div class="flex items-center gap-2 text-[10px] text-gray-400 shrink-0">
      <span>{{ p.windowSeconds ?? 60 }}s window</span>
      <span>QoS {{ p.qos ?? 0 }}</span>
      <span v-if="p.yLabel" class="ml-auto">{{ p.yLabel }}</span>
    </div>
  </div>
</template>
