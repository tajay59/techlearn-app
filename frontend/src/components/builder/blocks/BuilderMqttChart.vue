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
    ? (resolvedTopics.value[0].color ?? p.value.seriesColor ?? 'var(--brand-primary)')
    : 'var(--brand-primary)',
)
</script>

<template>
  <div class="flex h-full flex-col gap-2.5 p-4 font-sans">
    <div class="flex items-center gap-3 text-[13px]">
      <span class="font-semibold text-b-ink">{{ chartTypeLabel }} Chart</span>
      <span class="ml-auto min-w-0 truncate font-mono text-[12px] text-b-muted">{{
        topicLabel
      }}</span>
    </div>
    <div
      class="relative min-h-24 flex-1 overflow-hidden rounded-brand border border-b-border bg-b-card"
    >
      <svg
        class="absolute inset-0 size-full"
        viewBox="0 0 200 80"
        preserveAspectRatio="none"
        aria-hidden="true"
      >
        <polyline
          points="0,70 30,50 60,55 90,30 120,40 150,20 200,35"
          fill="none"
          :stroke="seriesColor"
          stroke-width="2"
          vector-effect="non-scaling-stroke"
          opacity="0.35"
        />
      </svg>
      <p class="absolute inset-x-0 bottom-2 text-center text-[12.5px] text-b-muted">
        live data in preview
      </p>
    </div>
    <div class="flex items-center gap-3 font-mono text-[12px] text-b-muted">
      <span>{{ p.windowSeconds ?? 60 }}s window</span>
      <span>QoS {{ p.qos ?? 0 }}</span>
      <span v-if="p.yLabel" class="ml-auto">{{ p.yLabel }}</span>
    </div>
  </div>
</template>
