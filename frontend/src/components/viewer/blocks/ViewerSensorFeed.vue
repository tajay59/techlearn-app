<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useMqttStore } from '@/stores/mqtt'
import MqttStatusBar from '@/components/shared/MqttStatusBar.vue'

interface LogEntry {
  topic: string
  value: string
  ts: number
}

const props = defineProps<{
  brokerId: string
  topics?: string[]
  displayMode?: 'table' | 'cards' | 'raw'
  maxMessages?: number
  showTimestamps?: boolean
  title?: string
  valueKey?: string
}>()

const mqtt = useMqttStore()

const DOT: Record<string, string> = {
  open: 'bg-st-success',
  connecting: 'bg-st-warning motion-safe:animate-pulse',
  closed: 'bg-st-danger',
  error: 'bg-st-danger',
}

const rawLog = ref<LogEntry[]>([])

const resolvedTopics = computed(() => props.topics ?? [])
const mode = computed(() => props.displayMode ?? 'table')
const maxMsg = computed(() => props.maxMessages ?? 50)

function extractValue(raw: string): string {
  if (props.valueKey) {
    try {
      const obj = JSON.parse(raw)
      const v = obj[props.valueKey]
      return v !== undefined ? String(v) : raw.slice(0, 60)
    } catch {
      return raw.slice(0, 60)
    }
  }
  return raw.slice(0, 60)
}

function formatTs(ts: number): string {
  return new Date(ts).toLocaleTimeString([], {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  })
}

// Per-topic live state
const topicStates = computed(() =>
  resolvedTopics.value.map(t => {
    const msg = mqtt.getLatest(props.brokerId, t)
    return {
      topic: t,
      status: mqtt.getStatus(props.brokerId, t),
      exhausted: mqtt.getExhausted(props.brokerId, t),
      value: msg ? extractValue(msg.value) : null,
      ts: msg?.ts ? new Date(msg.ts).getTime() : null,
    }
  }),
)

const statuses = computed(() => topicStates.value.map(s => s.status))
const exhausted = computed(() => topicStates.value.some(s => s.exhausted))
const lastAt = computed(() => Math.max(0, ...topicStates.value.map(s => s.ts ?? 0)) || null)

function reconnectAll() {
  resolvedTopics.value.forEach(t => mqtt.reconnect(props.brokerId, t))
}

// Watch all topics for raw log
watch(
  () => resolvedTopics.value.map(t => mqtt.getLatest(props.brokerId, t)),
  msgs => {
    if (mode.value !== 'raw') return
    msgs.forEach((msg, i) => {
      if (!msg) return
      const ts = msg.ts ? new Date(msg.ts).getTime() : Date.now()
      const entry: LogEntry = { topic: resolvedTopics.value[i], value: extractValue(msg.value), ts }
      rawLog.value.push(entry)
      if (rawLog.value.length > maxMsg.value) rawLog.value = rawLog.value.slice(-maxMsg.value)
    })
  },
)

// Reactive topic subscription management
watch(
  [() => props.brokerId, resolvedTopics],
  ([newBid, newTopics], [oldBid, oldTopics]) => {
    oldTopics.forEach(t => mqtt.unsubscribe(oldBid, t))
    rawLog.value = []
    newTopics.forEach(t => mqtt.subscribe(newBid, t))
  },
  { deep: true },
)

onMounted(() => {
  resolvedTopics.value.forEach(t => mqtt.subscribe(props.brokerId, t))
})

onUnmounted(() => {
  resolvedTopics.value.forEach(t => mqtt.unsubscribe(props.brokerId, t))
})
</script>

<template>
  <div class="overflow-hidden rounded-brand border border-b-border bg-b-card">
    <MqttStatusBar
      :statuses="statuses"
      :topics="resolvedTopics"
      :exhausted="exhausted"
      :last-at="lastAt"
      :on-reconnect="reconnectAll"
    />
    <p v-if="title" class="display px-4 pt-4 text-[15px] font-semibold text-b-ink">{{ title }}</p>

    <div v-if="!resolvedTopics.length" class="px-4 py-6 text-center text-[13px] text-b-muted">
      No topics configured.
    </div>

    <!-- ── TABLE MODE ──────────────────────────────────────────────────── -->
    <div v-else-if="mode === 'table'" class="divide-y divide-b-border">
      <div v-for="s in topicStates" :key="s.topic" class="flex items-center gap-3 px-4 py-2.5">
        <span class="size-2 shrink-0 rounded-full" :class="DOT[s.status]" />
        <span class="min-w-0 flex-1 truncate font-mono text-[12px] text-b-muted">{{
          s.topic
        }}</span>
        <span
          class="whitespace-nowrap font-mono text-[14px] tabular-nums"
          :class="s.value === null ? 'text-b-muted' : 'font-semibold text-b-ink'"
        >
          {{ s.value ?? '—' }}
        </span>
        <span
          v-if="showTimestamps !== false"
          class="w-18 shrink-0 text-right font-mono text-[12px] tabular-nums text-b-muted"
        >
          {{ s.ts ? formatTs(s.ts) : '—' }}
        </span>
      </div>
    </div>

    <!-- ── CARDS MODE ──────────────────────────────────────────────────── -->
    <!-- Cells split by hairlines: the 1px gaps show the colour behind them -->
    <div
      v-else-if="mode === 'cards'"
      class="mt-4 grid grid-cols-[repeat(auto-fit,minmax(150px,1fr))] gap-px border-t border-b-border bg-b-border"
    >
      <div v-for="s in topicStates" :key="s.topic" class="min-w-0 bg-b-card p-4">
        <div class="flex items-center gap-2">
          <span class="size-2 shrink-0 rounded-full" :class="DOT[s.status]" />
          <span class="min-w-0 truncate font-mono text-[12px] text-b-muted">{{ s.topic }}</span>
        </div>
        <div
          class="mt-2 truncate font-mono text-[22px] leading-tight tabular-nums"
          :class="s.value === null ? 'text-b-muted' : 'font-semibold text-b-ink'"
        >
          {{ s.value ?? '—' }}
        </div>
        <div
          v-if="showTimestamps !== false"
          class="mt-1 font-mono text-[12px] tabular-nums text-b-muted"
        >
          {{ s.ts ? formatTs(s.ts) : 'Waiting…' }}
        </div>
      </div>
    </div>

    <!-- ── RAW MODE ────────────────────────────────────────────────────── -->
    <div
      v-else-if="mode === 'raw'"
      class="code-dark mt-4 max-h-70 overflow-y-auto bg-(--code-panel) p-4 font-mono text-[12px] leading-relaxed"
      role="log"
      aria-live="off"
      tabindex="0"
      :aria-label="title || 'Messages'"
    >
      <div v-if="!rawLog.length" class="text-(--code-muted)">Waiting for messages…</div>
      <div v-for="(entry, i) in rawLog" :key="i" class="flex gap-3">
        <span class="w-18 shrink-0 tabular-nums text-(--code-muted)">{{ formatTs(entry.ts) }}</span>
        <span class="max-w-45 shrink-0 truncate text-(--code-muted)">{{ entry.topic }}</span>
        <span class="min-w-0 flex-1 truncate text-(--code-ink)">{{ entry.value }}</span>
      </div>
    </div>
  </div>
</template>
