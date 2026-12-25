<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useMqttStore } from '@/stores/mqtt'
import MqttStatusBar from '@/components/shared/MqttStatusBar.vue'
import { useChart } from '@/composables/useChart'
import { chartColor } from '@/utils/chartTheme'
import { formatPlain, formatReading, readNumber, sentAt } from '@/utils/liveData'

const props = defineProps<{
  brokerId: string
  topic: string
  label?: string
  unit?: string
  min?: number
  max?: number
  decimalPlaces?: number
  valueKey?: string
  colorZones?: { from: number; to: number; color: string }[]
}>()

const mqtt = useMqttStore()

const gaugeEl = ref<HTMLElement | null>(null)
const connStatus = computed(() => mqtt.getStatus(props.brokerId, props.topic))
const lastAt = computed(() => sentAt(mqtt.getLatest(props.brokerId, props.topic)))
const hasData = computed(() => mqtt.getLatest(props.brokerId, props.topic) !== undefined)

const resolvedMin = computed(() => props.min ?? 0)
const resolvedMax = computed(() => props.max ?? 100)

const value = computed(() => {
  const msg = mqtt.getLatest(props.brokerId, props.topic)
  return msg ? readNumber(msg.value, props.valueKey) : null
})

// The zone the value is in: the author's, or the default thirds of the scale.
const zone = computed(() => {
  if (value.value === null) return null
  const n = Math.min(resolvedMax.value, Math.max(resolvedMin.value, value.value))
  const own = props.colorZones ?? []
  const base = resolvedMin.value
  const range = resolvedMax.value - base
  const zones = own.length
    ? own
    : [
        { from: base, to: base + range * 0.6, color: 'var(--st-success)', name: 'normal' },
        {
          from: base + range * 0.6,
          to: base + range * 0.8,
          color: 'var(--st-warning)',
          name: 'high',
        },
        {
          from: base + range * 0.8,
          to: resolvedMax.value,
          color: 'var(--st-danger)',
          name: 'very high',
        },
      ]
  // The last match, so a value on a boundary is in the higher zone.
  const found = [...zones].reverse().find(z => n >= z.from && n <= z.to)
  if (!found) return null
  return {
    color: found.color,
    name:
      'name' in found
        ? String(found.name)
        : `${formatPlain(found.from)} to ${formatPlain(found.to)}`,
  }
})

// ── Gauge (Design Brief 8.3): a 240° arc filled up to the value, no needle ────

const { failed } = useChart(gaugeEl, () => {
  const fill = chartColor(zone.value?.color, 'var(--brand-primary)')
  const min = resolvedMin.value
  const max = resolvedMax.value

  return {
    animation: false,
    aria: {
      enabled: true,
      label: {
        description: `${props.label || 'Gauge'}: ${value.value === null ? 'no value yet' : formatReading(value.value, props.decimalPlaces, props.unit)}, on a scale from ${min} to ${max}`,
      },
    },
    series: [
      {
        type: 'gauge',
        startAngle: 210,
        endAngle: -30,
        center: ['50%', '58%'],
        radius: '95%',
        min,
        max,
        splitNumber: 1, // labels at the two ends only
        pointer: { show: false },
        progress: {
          show: value.value !== null,
          width: 14,
          roundCap: false,
          itemStyle: { color: fill },
        },
        axisLine: { lineStyle: { width: 14 } },
        axisTick: { show: false },
        splitLine: { show: false },
        axisLabel: { distance: 20 },
        title: { show: false },
        detail: {
          valueAnimation: false,
          offsetCenter: [0, '5%'],
          formatter: () =>
            value.value === null
              ? '—'
              : formatReading(value.value, props.decimalPlaces, props.unit),
          fontSize: 20,
          fontWeight: 700,
        },
        data: [
          { value: Math.min(max, Math.max(min, value.value ?? min)), name: props.label ?? '' },
        ],
      },
    ],
  }
})

// ── Watchers ──────────────────────────────────────────────────────────────────

watch([() => props.brokerId, () => props.topic], ([nb, nt], [ob, ot]) => {
  mqtt.unsubscribe(ob, ot)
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

    <div class="flex flex-col items-center gap-1 p-4">
      <p v-if="label" class="text-[13px] font-medium text-b-ink2">{{ label }}</p>

      <div class="relative w-full">
        <div ref="gaugeEl" class="h-45 w-full" />
        <div
          v-if="!hasData && connStatus === 'open'"
          class="pointer-events-none absolute inset-x-0 bottom-0 text-center text-[13px] text-b-muted"
        >
          Waiting for data…
        </div>
        <div
          v-if="failed"
          class="absolute inset-0 grid place-items-center px-4 text-center text-[13px] text-st-danger"
        >
          The gauge couldn't load. Reload the page to try again.
        </div>
      </div>

      <!-- The zone in words: colour is never the only signal -->
      <p v-if="zone" class="text-[13px] font-medium text-b-ink2">{{ zone.name }}</p>
    </div>
  </div>
</template>
