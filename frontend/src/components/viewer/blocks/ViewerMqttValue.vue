<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useMqttStore } from '@/stores/mqtt'
import MqttStatusBar from '@/components/shared/MqttStatusBar.vue'
import { useChart } from '@/composables/useChart'
import { chartColor } from '@/utils/chartTheme'
import { formatReading, readNumber, sentAt } from '@/utils/liveData'

const props = defineProps<{
  brokerId: string
  topic: string
  label?: string
  unit?: string
  decimalPlaces?: number
  valueKey?: string
  windowSeconds?: number
  showSparkline?: boolean
  showStats?: boolean
  thresholds?: { value: number; color: string; label: string }[]
}>()

const mqtt = useMqttStore()

const sparklineEl = ref<HTMLElement | null>(null)
const buffer = ref<{ time: number; value: number }[]>([])

const windowMs = computed(() => (props.windowSeconds ?? 60) * 1000)
const connStatus = computed(() => mqtt.getStatus(props.brokerId, props.topic))
const lastAt = computed(() => sentAt(mqtt.getLatest(props.brokerId, props.topic)))

const raw = computed(() => mqtt.getLatest(props.brokerId, props.topic)?.value ?? null)

const numeric = computed(() => {
  if (raw.value === null) return null
  return readNumber(raw.value, props.valueKey)
})

const displayValue = computed(() => {
  if (numeric.value === null) return '—'
  return formatReading(numeric.value, props.decimalPlaces)
})

const activeThreshold = computed(() => {
  if (!props.thresholds?.length || numeric.value === null) return null
  return (
    [...props.thresholds].sort((a, b) => b.value - a.value).find(t => numeric.value! >= t.value) ??
    null
  )
})

const accentColor = computed(() => activeThreshold.value?.color ?? 'var(--brand-primary)')

const stats = computed(() => {
  const vals = buffer.value.map(d => d.value)
  if (!vals.length) return null
  const min = Math.min(...vals)
  const max = Math.max(...vals)
  const avg = vals.reduce((a, b) => a + b, 0) / vals.length
  return { min, max, avg }
})

function fmt(n: number): string {
  return formatReading(n, props.decimalPlaces)
}

// ── Sparkline (Design Brief 8.4) ──────────────────────────────────────────────

useChart(sparklineEl, () => {
  const color = chartColor(accentColor.value, 'var(--brand-primary)')
  return {
    animation: false,
    grid: { left: 0, right: 0, top: 3, bottom: 3 },
    xAxis: { type: 'time', show: false },
    yAxis: { type: 'value', show: false, scale: true },
    series: [
      {
        type: 'line',
        showSymbol: false,
        silent: true,
        lineStyle: { color, width: 2 },
        data: buffer.value.map(d => [d.time, d.value]),
      },
    ],
  }
})

// ── Watchers ──────────────────────────────────────────────────────────────────

// New message → push to buffer, prune, update sparkline
watch(
  () => mqtt.getLatest(props.brokerId, props.topic),
  msg => {
    if (!msg) return
    const n = readNumber(msg.value, props.valueKey)
    if (n === null) return
    const ts = msg.ts ? new Date(msg.ts).getTime() : Date.now()
    const cutoff = Date.now() - windowMs.value
    buffer.value = [...buffer.value, { time: ts, value: n }]
      .filter(d => d.time >= cutoff)
      .slice(-500)
  },
)

// Window change → prune buffer immediately
watch(windowMs, ms => {
  buffer.value = buffer.value.filter(d => d.time >= Date.now() - ms)
})

// Reactive broker/topic change
watch([() => props.brokerId, () => props.topic], ([nb, nt], [ob, ot]) => {
  mqtt.unsubscribe(ob, ot)
  buffer.value = []
  mqtt.subscribe(nb, nt)
})

// ── Lifecycle ─────────────────────────────────────────────────────────────────

onMounted(() => mqtt.subscribe(props.brokerId, props.topic))

onUnmounted(() => mqtt.unsubscribe(props.brokerId, props.topic))
</script>

<template>
  <div class="overflow-hidden rounded-brand border border-b-border bg-b-card">
    <MqttStatusBar
      :statuses="[connStatus]"
      :topics="[topic]"
      :exhausted="mqtt.getExhausted(brokerId, topic)"
      :last-at="lastAt"
      :on-reconnect="() => mqtt.reconnect(brokerId, topic)"
    />

    <div class="min-w-0 p-4">
      <p v-if="label" class="text-[13px] font-medium text-b-ink2">{{ label }}</p>

      <div class="mt-1 flex flex-wrap items-baseline gap-x-2 gap-y-1">
        <span
          class="display text-[40px] font-semibold leading-none tabular-nums"
          :style="{ color: accentColor }"
          >{{ displayValue }}</span
        >
        <span v-if="unit" class="font-mono text-[14px] text-b-muted">{{ unit }}</span>
        <!-- What the threshold means, in words beside its colour -->
        <span
          v-if="activeThreshold"
          class="ml-1 inline-flex items-center gap-1.5 text-[13px] font-medium text-b-ink2"
        >
          <span class="size-2 rounded-full" :style="{ background: accentColor }" />
          {{ activeThreshold.label }}
        </span>
      </div>

      <div
        v-if="showSparkline !== false"
        ref="sparklineEl"
        class="mt-3 h-8 overflow-hidden"
        aria-hidden="true"
      />

      <div
        v-if="showStats !== false && stats"
        class="mt-2 flex flex-wrap gap-x-4 gap-y-1 font-mono text-[12px] tabular-nums text-b-muted"
      >
        <span
          ><span aria-hidden="true">↓ </span><span class="sr-only">lowest </span
          >{{ fmt(stats.min) }}</span
        >
        <span
          ><span aria-hidden="true">↑ </span><span class="sr-only">highest </span
          >{{ fmt(stats.max) }}</span
        >
        <span
          ><span aria-hidden="true">~ </span><span class="sr-only">average </span
          >{{ fmt(stats.avg) }}</span
        >
      </div>

      <div v-if="numeric === null && connStatus === 'open'" class="mt-1 text-[13px] text-b-muted">
        Waiting for data…
      </div>
    </div>
  </div>
</template>
