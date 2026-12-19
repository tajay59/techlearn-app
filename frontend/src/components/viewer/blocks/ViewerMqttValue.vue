<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useMqttStore } from '@/stores/mqtt'
import { useThemeStore } from '@/stores/theme'
import MqttStatusBar from '@/components/shared/MqttStatusBar.vue'
import { chartColor, useChart } from '@/composables/useChart'
import { formatReading, readNumber } from '@/utils/liveData'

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

const sparklineEl  = ref<HTMLElement | null>(null)
const buffer       = ref<{ time: number; value: number }[]>([])

const windowMs      = computed(() => (props.windowSeconds ?? 60) * 1000)
const connStatus = computed(() => mqtt.getStatus(props.brokerId, props.topic))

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
  return [...props.thresholds]
    .sort((a, b) => b.value - a.value)
    .find(t => numeric.value! >= t.value) ?? null
})

const accentColor = computed(() =>
  activeThreshold.value?.color ?? 'var(--brand-primary, #1a73e8)'
)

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

const theme = useThemeStore()

useChart(sparklineEl, () => {
  void theme.theme   // redraw when the site's colours arrive
  const color = chartColor(accentColor.value, '#1f8a5b')
  return {
    animation: false,
    grid: { left: 0, right: 0, top: 3, bottom: 3 },
    xAxis: { type: 'time', show: false },
    yAxis: { type: 'value', show: false, scale: true },
    series: [{
      type: 'line',
      showSymbol: false,
      silent: true,
      lineStyle: { color, width: 2 },
      data: buffer.value.map(d => [d.time, d.value]),
    }],
  }
})

// ── Watchers ──────────────────────────────────────────────────────────────────

// New message → push to buffer, prune, update sparkline
watch(
  () => mqtt.getLatest(props.brokerId, props.topic),
  (msg) => {
    if (!msg) return
    const n = readNumber(msg.value, props.valueKey)
    if (n === null) return
    const ts = msg.ts ? new Date(msg.ts).getTime() : Date.now()
    const cutoff = Date.now() - windowMs.value
    buffer.value = [...buffer.value, { time: ts, value: n }].filter(d => d.time >= cutoff).slice(-500)
  },
)

// Window change → prune buffer immediately
watch(windowMs, (ms) => {
  buffer.value = buffer.value.filter(d => d.time >= Date.now() - ms)
})

// Reactive broker/topic change
watch(
  [() => props.brokerId, () => props.topic],
  ([nb, nt], [ob, ot]) => {
    mqtt.unsubscribe(ob, ot)
    buffer.value = []
    mqtt.subscribe(nb, nt)
  },
)

// ── Lifecycle ─────────────────────────────────────────────────────────────────

onMounted(() => mqtt.subscribe(props.brokerId, props.topic))

onUnmounted(() => mqtt.unsubscribe(props.brokerId, props.topic))
</script>

<template>
  <div class="mqv-tile">
    <!-- Left accent bar -->
    <div class="mqv-accent" :style="{ background: accentColor }" />

    <div class="mqv-body">
      <!-- Status bar -->
      <MqttStatusBar
        :statuses="[connStatus]"
        :topics="[topic]"
        :exhausted="mqtt.getExhausted(brokerId, topic)"
        :on-reconnect="() => mqtt.reconnect(brokerId, topic)"
      />

      <!-- Label -->
      <p v-if="label" class="mqv-label">{{ label }}</p>

      <!-- Value -->
      <div class="mqv-value-row">
        <span class="mqv-number" :style="{ color: accentColor }">{{ displayValue }}</span>
        <span v-if="unit" class="mqv-unit">{{ unit }}</span>
      </div>

      <!-- Sparkline -->
      <div v-if="showSparkline !== false" ref="sparklineEl" class="mqv-sparkline" aria-hidden="true" />

      <!-- Min / Max / Avg -->
      <div v-if="showStats !== false && stats" class="mqv-stats">
        <span class="mqv-stat">
          <span class="mqv-stat-icon">↓</span>{{ fmt(stats.min) }}
        </span>
        <span class="mqv-stat">
          <span class="mqv-stat-icon">↑</span>{{ fmt(stats.max) }}
        </span>
        <span class="mqv-stat">
          <span class="mqv-stat-icon">~</span>{{ fmt(stats.avg) }}
        </span>
      </div>

      <!-- Threshold badge -->
      <span
        v-if="activeThreshold"
        class="mqv-badge"
        :style="{ background: accentColor }"
      >{{ activeThreshold.label }}</span>

      <!-- Empty state -->
      <div v-if="numeric === null && connStatus === 'open'" class="mqv-waiting">
        Waiting for data…
      </div>
    </div>
  </div>
</template>

<style scoped>
.mqv-tile {
  display: flex;
  background: var(--surface, #f8f9fa);
  border: 1px solid var(--color-border, #e5e7eb);
  border-radius: var(--border-radius, 8px);
  overflow: hidden;
  min-height: 80px;
}

.mqv-accent {
  width: 4px;
  flex-shrink: 0;
  transition: background 0.3s;
}

.mqv-body {
  flex: 1;
  padding: 0.75rem 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
  min-width: 0;
}

.mqv-label {
  font-size: 0.8rem;
  font-weight: 500;
  color: var(--text-secondary, #5f6368);
  margin: 0;
}

.mqv-value-row {
  display: flex;
  align-items: baseline;
  gap: 0.3rem;
}

.mqv-number {
  font-size: 2.25rem;
  font-weight: 700;
  line-height: 1;
  transition: color 0.3s;
}

.mqv-unit {
  font-size: 0.95rem;
  color: var(--text-secondary, #5f6368);
}

.mqv-sparkline {
  margin-top: 0.25rem;
  height: 32px;
  overflow: hidden;
}

.mqv-stats {
  display: flex;
  gap: 0.75rem;
  margin-top: 0.1rem;
}

.mqv-stat {
  font-size: 0.7rem;
  color: var(--text-secondary, #6b7280);
  display: flex;
  align-items: center;
  gap: 2px;
}

.mqv-stat-icon {
  font-size: 0.6rem;
  opacity: 0.7;
}

.mqv-badge {
  display: inline-block;
  font-size: 0.65rem;
  font-weight: 600;
  color: white;
  padding: 2px 8px;
  border-radius: 999px;
  margin-top: 2px;
  width: fit-content;
  transition: background 0.3s;
}

.mqv-waiting {
  font-size: 0.75rem;
  color: var(--text-secondary, #9ca3af);
  margin-top: 0.25rem;
}
</style>
