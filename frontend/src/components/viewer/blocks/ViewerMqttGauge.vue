<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useMqttStore } from '@/stores/mqtt'
import { useThemeStore } from '@/stores/theme'
import MqttStatusBar from '@/components/shared/MqttStatusBar.vue'
import { chartColor, useChart } from '@/composables/useChart'
import { formatPlain, formatReading, readNumber } from '@/utils/liveData'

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
        { from: base, to: base + range * 0.6, color: '#1f8a5b', name: 'normal' },
        { from: base + range * 0.6, to: base + range * 0.8, color: '#8a6d00', name: 'high' },
        { from: base + range * 0.8, to: resolvedMax.value, color: '#c5221f', name: 'very high' },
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

const MONO = "'JetBrains Mono', ui-monospace, monospace"
const theme = useThemeStore()

const { failed } = useChart(gaugeEl, () => {
  void theme.theme // redraw when the site's colours arrive
  const track = chartColor('var(--b-border)', '#e4e7ed')
  const muted = chartColor('var(--b-muted)', '#5b6573')
  const ink = chartColor('var(--b-ink)', '#0e1116')
  const fill = chartColor(zone.value?.color ?? 'var(--brand-primary)', '#1f8a5b')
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
        axisLine: { lineStyle: { width: 14, color: [[1, track]] } },
        axisTick: { show: false },
        splitLine: { show: false },
        axisLabel: { color: muted, fontFamily: MONO, fontSize: 11, distance: 20 },
        title: { show: false },
        detail: {
          valueAnimation: false,
          offsetCenter: [0, '5%'],
          formatter: () =>
            value.value === null
              ? '—'
              : formatReading(value.value, props.decimalPlaces, props.unit),
          color: ink,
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
  <div class="mqg-widget">
    <MqttStatusBar
      :statuses="[connStatus]"
      :topics="[topic]"
      :exhausted="mqtt.getExhausted(brokerId, topic)"
      :on-reconnect="() => mqtt.reconnect(brokerId, topic)"
    />

    <p v-if="label" class="mqg-label">{{ label }}</p>

    <div class="mqg-chart-wrap">
      <div ref="gaugeEl" class="mqg-chart" />
      <div v-if="!hasData && connStatus === 'open'" class="mqg-waiting">Waiting for data…</div>
      <div v-if="failed" class="mqg-waiting">
        The gauge couldn't load. Reload the page to try again.
      </div>
    </div>

    <!-- The zone in words: colour is never the only signal -->
    <p v-if="zone" class="mqg-label">{{ zone.name }}</p>
  </div>
</template>

<style scoped>
.mqg-widget {
  background: var(--surface, #f8f9fa);
  border: 1px solid var(--color-border, #e5e7eb);
  border-radius: var(--border-radius, 8px);
  padding: 0.75rem 1rem 0.5rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.25rem;
}

.mqg-label {
  font-size: 0.8rem;
  font-weight: 500;
  color: var(--text-secondary, #6b7280);
  text-align: center;
  margin: 0;
}

.mqg-chart-wrap {
  position: relative;
  width: 100%;
}

.mqg-chart {
  width: 100%;
  height: 180px;
}

.mqg-waiting {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: flex-end;
  justify-content: center;
  font-size: 0.75rem;
  color: var(--text-secondary, #9ca3af);
  pointer-events: none;
}
</style>
