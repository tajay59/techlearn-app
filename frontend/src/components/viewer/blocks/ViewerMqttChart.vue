<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useMqttStore } from '@/stores/mqtt'
import { useThemeStore } from '@/stores/theme'
import MqttStatusBar from '@/components/shared/MqttStatusBar.vue'
import { chartColor, useChart } from '@/composables/useChart'
import { formatPlain, readNumber } from '@/utils/liveData'

interface TopicDef {
  topic: string
  label?: string
  color?: string
}

const props = defineProps<{
  brokerId: string
  topic?: string
  topics?: TopicDef[]
  chartType?: 'line' | 'bar' | 'area'
  windowSeconds?: number
  yLabel?: string
  title?: string
  seriesColor?: string
  tooltipSuffix?: string
  valueKey?: string
  maxPoints?: number
  thresholds?: { value: number; color: string; label: string }[]
}>()

const mqtt = useMqttStore()
const chartContainer = ref<HTMLDivElement | null>(null)
const windowMs = computed(() => (props.windowSeconds ?? 60) * 1000)

// Resolve single topic or multi-topic array
const resolvedTopics = computed<TopicDef[]>(() =>
  props.topics?.length ? props.topics : props.topic ? [{ topic: props.topic }] : [],
)

// Per-topic sliding buffers
const buffers = ref<Map<string, { time: number; value: number }[]>>(new Map())

// Fix #12: composite status across all topics
const topicStatuses = computed(() =>
  resolvedTopics.value.map(t => mqtt.getStatus(props.brokerId, t.topic)),
)
const connStatus = computed(() => {
  const ss = topicStatuses.value
  if (ss.every(s => s === 'open')) return 'open'
  if (ss.some(s => s === 'connecting')) return 'connecting'
  return 'error'
})

// Fix #1/#2: exhausted state from store
const exhausted = computed(() =>
  resolvedTopics.value.some(t => mqtt.getExhausted(props.brokerId, t.topic)),
)

// Fix #13: empty state
const hasData = computed(() =>
  resolvedTopics.value.some(t => (buffers.value.get(t.topic)?.length ?? 0) > 0),
)

// ── Chart (Design Brief 8.2) ──────────────────────────────────────────────────

const MAX_POINTS = 2000
const MONO = "'JetBrains Mono', ui-monospace, monospace"
// Series after the first; the first takes the author's or the brand's colour.
const PALETTE = ['#0072b2', '#c25400', '#b4407f', '#7a5cc2', '#8a6d00']

const theme = useThemeStore()

function topicColor(t: TopicDef, i: number): string {
  if (i === 0) return chartColor(t.color ?? props.seriesColor ?? 'var(--brand-primary)', '#1f8a5b')
  return chartColor(t.color, PALETTE[(i - 1) % PALETTE.length])
}

const clock = (ms: number) =>
  new Date(ms).toLocaleTimeString([], {
    hour12: false,
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  })

const reading = (n: number) => formatPlain(n, props.tooltipSuffix)

// The chart in words, for everyone: the latest value, the range, and any
// threshold it is at or above.
const summary = computed(() =>
  resolvedTopics.value.flatMap(t => {
    const values = (buffers.value.get(t.topic) ?? []).map(d => d.value)
    if (!values.length) return []
    const latest = values[values.length - 1]
    const crossed = [...(props.thresholds ?? [])]
      .sort((a, b) => b.value - a.value)
      .find(th => latest >= th.value)
    const parts = [
      `latest ${reading(latest)}`,
      `min ${reading(Math.min(...values))}`,
      `max ${reading(Math.max(...values))}`,
    ]
    if (crossed) parts.push(`at or above ${crossed.label || reading(crossed.value)}`)
    const name = resolvedTopics.value.length > 1 ? `${t.label || t.topic}: ` : ''
    return [name + parts.join(' · ')]
  }),
)

const { failed } = useChart(chartContainer, () => {
  void theme.theme // redraw when the site's colours arrive
  const muted = chartColor('var(--b-muted)', '#5b6573')
  const border = chartColor('var(--b-border)', '#e4e7ed')
  const card = chartColor('var(--b-card)', '#ffffff')
  const ink = chartColor('var(--b-ink)', '#0e1116')
  const several = resolvedTopics.value.length > 1

  return {
    animation: false,
    aria: {
      enabled: true,
      label: {
        description: `${props.title || props.yLabel || 'Live chart'}. ${summary.value.join('. ') || 'No data yet'}`,
      },
    },
    grid: { left: 8, right: 16, top: several ? 56 : 32, bottom: 8, containLabel: true },
    legend: { show: several, top: 0, textStyle: { color: muted, fontSize: 11 } },
    xAxis: {
      type: 'time',
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { show: false },
      axisLabel: {
        color: muted,
        fontFamily: MONO,
        fontSize: 11,
        hideOverlap: true,
        formatter: clock,
      },
    },
    yAxis: {
      type: 'value',
      scale: props.chartType !== 'bar',
      name: props.yLabel ?? '',
      nameLocation: 'end',
      nameTextStyle: { color: muted, fontSize: 11, align: 'left' },
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: border } },
      axisLabel: { color: muted, fontFamily: MONO, fontSize: 11 },
    },
    tooltip: {
      trigger: 'axis',
      // Drawn as text, not HTML: topics and labels are written by authors.
      renderMode: 'richText',
      confine: true,
      backgroundColor: card,
      borderColor: border,
      borderWidth: 1,
      textStyle: { color: ink, fontSize: 12 },
      formatter: (points: any) => {
        const list = Array.isArray(points) ? points : [points]
        if (!list.length) return ''
        const lines = list.map((pt: any) => {
          const value = reading(pt.value[1])
          return several ? `${pt.seriesName}: ${value}` : value
        })
        return [clock(list[0].value[0]), ...lines].join('\n')
      },
    },
    series: resolvedTopics.value.map((t, i) => {
      const color = topicColor(t, i)
      const common = {
        name: t.label || t.topic,
        data: (buffers.value.get(t.topic) ?? []).map(d => [d.time, d.value]),
        itemStyle: { color },
        // Thresholds belong to the axis, so one series carries them all.
        markLine:
          i > 0
            ? undefined
            : {
                silent: true,
                symbol: 'none',
                data: (props.thresholds ?? []).map(th => {
                  const line = chartColor(th.color, muted)
                  return {
                    yAxis: th.value,
                    lineStyle: { color: line, type: 'dashed', width: 1.5 },
                    label: {
                      formatter: () => th.label || String(th.value),
                      position: 'insideEndTop',
                      color: line,
                      fontSize: 11,
                    },
                  }
                }),
              },
      }
      if (props.chartType === 'bar') return { ...common, type: 'bar', barMaxWidth: 16 }
      return {
        ...common,
        type: 'line',
        showSymbol: false,
        lineStyle: { color, width: 2 },
        areaStyle: props.chartType === 'area' ? { color, opacity: 0.12 } : undefined,
      }
    }),
  }
})

function handleReconnect() {
  resolvedTopics.value.forEach(t => mqtt.reconnect(props.brokerId, t.topic))
}

onMounted(() => {
  resolvedTopics.value.forEach(t => {
    buffers.value.set(t.topic, [])
    mqtt.subscribe(props.brokerId, t.topic)
  })
})

onUnmounted(() => {
  resolvedTopics.value.forEach(t => mqtt.unsubscribe(props.brokerId, t.topic))
})

// Watch all topics for new messages
const seen = new Map<string, unknown>()
watch(
  () => resolvedTopics.value.map(t => mqtt.getLatest(props.brokerId, t.topic)),
  msgs => {
    const now = Date.now()
    const cutoff = now - windowMs.value
    const cap = Math.min(props.maxPoints || 1000, MAX_POINTS)
    msgs.forEach((msg, i) => {
      if (!msg) return
      const n = readNumber(msg.value, props.valueKey)
      if (n === null) return
      // Fix #8: prefer broker timestamp
      const ts = msg.ts ? new Date(msg.ts).getTime() : now
      const key = resolvedTopics.value[i].topic
      const last = buffers.value.get(key) ?? []
      // This runs when any topic has news: skip the messages already kept.
      if (seen.get(key) === msg) return
      seen.set(key, msg)
      const buf = [...last, { time: ts, value: n }]
      // Fix #10: cap before time-based prune
      const pruned = buf.filter(d => d.time >= cutoff)
      buffers.value.set(key, pruned.length > cap ? pruned.slice(-cap) : pruned)
    })
  },
)

// Fix #4: prune buffers immediately when window changes
watch(windowMs, ms => {
  const cutoff = Date.now() - ms
  resolvedTopics.value.forEach(t => {
    const buf = buffers.value.get(t.topic) ?? []
    buffers.value.set(
      t.topic,
      buf.filter(d => d.time >= cutoff),
    )
  })
})

// Fix #6: reactive topic subscription — subscribe/unsubscribe on topic changes
watch(
  resolvedTopics,
  (next, prev) => {
    const prevSet = new Set(prev.map(t => t.topic))
    const nextSet = new Set(next.map(t => t.topic))

    prev
      .filter(t => !nextSet.has(t.topic))
      .forEach(t => {
        mqtt.unsubscribe(props.brokerId, t.topic)
        buffers.value.delete(t.topic)
        seen.delete(t.topic)
      })
    next
      .filter(t => !prevSet.has(t.topic))
      .forEach(t => {
        buffers.value.set(t.topic, [])
        mqtt.subscribe(props.brokerId, t.topic)
      })
  },
  { deep: true },
)
</script>

<template>
  <div class="mqtt-chart-widget">
    <!-- Fix #7/#11/#12: shared status bar with composite status + topic pills -->
    <MqttStatusBar
      :statuses="topicStatuses"
      :topics="resolvedTopics.map(t => t.topic)"
      :labels="resolvedTopics.map(t => t.label)"
      :colors="resolvedTopics.map(t => t.color)"
      :exhausted="exhausted"
      :on-reconnect="handleReconnect"
    />

    <!-- Optional title -->
    <p v-if="title" class="mqc-title">{{ title }}</p>

    <!-- Chart + empty state wrapper -->
    <div class="mqc-chart-wrap">
      <div ref="chartContainer" class="mqc-chart" />

      <!-- Fix #13: waiting for data overlay -->
      <div v-if="!hasData && connStatus === 'open'" class="mqc-empty">
        <span>Waiting for data…</span>
      </div>

      <!-- The chart code didn't download -->
      <div v-if="failed" class="mqc-fallback">
        The chart couldn't load. Reload the page to try again.
      </div>
    </div>

    <p v-for="line in summary" :key="line" class="mqc-summary">{{ line }}</p>
  </div>
</template>

<style scoped>
.mqtt-chart-widget {
  background: var(--surface, #f8f9fa);
  border: 1px solid var(--color-border, #e5e7eb);
  border-radius: var(--border-radius, 8px);
  padding: 0.75rem;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  height: 100%;
  min-height: 180px;
}

.mqc-title {
  font-size: 0.75rem;
  font-weight: 600;
  color: var(--text-primary, #374151);
  margin: 0;
}

.mqc-chart-wrap {
  flex: 1;
  position: relative;
  min-height: 240px;
}

/* Fills the wrapper, whose height may come from min-height alone. */
.mqc-chart {
  position: absolute;
  inset: 0;
}

.mqc-empty {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.75rem;
  color: var(--text-secondary, #9ca3af);
  pointer-events: none;
}

.mqc-summary {
  font-size: 0.75rem;
  color: var(--text-secondary, #5b6573);
  margin: 0;
}

.mqc-fallback {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.75rem;
  color: #ef4444;
}
</style>
