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
  <div class="sf-widget">
    <!-- Header -->
    <div class="sf-header">
      <MqttStatusBar
        :statuses="statuses"
        :topics="resolvedTopics"
        :exhausted="exhausted"
        :on-reconnect="reconnectAll"
      />
      <p v-if="title" class="sf-title">{{ title }}</p>
    </div>

    <!-- Empty state -->
    <div v-if="!resolvedTopics.length" class="sf-empty">No topics configured.</div>

    <!-- ── TABLE MODE ──────────────────────────────────────────────────── -->
    <template v-else-if="mode === 'table'">
      <div class="sf-table">
        <div v-for="s in topicStates" :key="s.topic" class="sf-row">
          <span
            class="sf-dot"
            :class="{
              'sf-dot--open': s.status === 'open',
              'sf-dot--connecting': s.status === 'connecting',
              'sf-dot--error': s.status === 'error' || s.status === 'closed',
            }"
          />
          <span class="sf-row-topic">{{ s.topic }}</span>
          <span class="sf-row-value" :class="{ 'sf-row-value--empty': s.value === null }">
            {{ s.value ?? '—' }}
          </span>
          <span v-if="showTimestamps !== false" class="sf-row-ts">
            {{ s.ts ? formatTs(s.ts) : '—' }}
          </span>
        </div>
      </div>
    </template>

    <!-- ── CARDS MODE ──────────────────────────────────────────────────── -->
    <template v-else-if="mode === 'cards'">
      <div class="sf-cards">
        <div v-for="s in topicStates" :key="s.topic" class="sf-card">
          <div class="sf-card-header">
            <span
              class="sf-dot"
              :class="{
                'sf-dot--open': s.status === 'open',
                'sf-dot--connecting': s.status === 'connecting',
                'sf-dot--error': s.status === 'error' || s.status === 'closed',
              }"
            />
            <span class="sf-card-topic">{{ s.topic }}</span>
          </div>
          <div class="sf-card-value" :class="{ 'sf-card-value--empty': s.value === null }">
            {{ s.value ?? '—' }}
          </div>
          <div v-if="showTimestamps !== false" class="sf-card-ts">
            {{ s.ts ? formatTs(s.ts) : 'Waiting…' }}
          </div>
        </div>
      </div>
    </template>

    <!-- ── RAW MODE ────────────────────────────────────────────────────── -->
    <template v-else-if="mode === 'raw'">
      <div class="sf-log">
        <div v-if="!rawLog.length" class="sf-log-empty">Waiting for messages…</div>
        <div v-for="(entry, i) in rawLog" :key="i" class="sf-log-row">
          <span class="sf-log-ts">{{ formatTs(entry.ts) }}</span>
          <span class="sf-log-topic">{{ entry.topic }}</span>
          <span class="sf-log-val">{{ entry.value }}</span>
        </div>
      </div>
    </template>
  </div>
</template>

<style scoped>
.sf-widget {
  background: var(--surface, #f8f9fa);
  border: 1px solid var(--color-border, #e5e7eb);
  border-radius: var(--border-radius, 8px);
  padding: 0.75rem 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.sf-header {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.sf-title {
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--text-primary, #374151);
  margin: 0;
}

.sf-empty {
  font-size: 0.75rem;
  color: var(--text-secondary, #9ca3af);
  text-align: center;
  padding: 1rem 0;
}

/* ── Table ── */
.sf-table {
  display: flex;
  flex-direction: column;
  gap: 0;
  border: 1px solid var(--color-border, #e5e7eb);
  border-radius: var(--brand-radius);
  overflow: hidden;
}

.sf-row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0.5rem 0.75rem;
  border-bottom: 1px solid var(--color-border, #f3f4f6);
}
.sf-row:last-child {
  border-bottom: none;
}
.sf-row:nth-child(even) {
  background: rgba(0, 0, 0, 0.015);
}

.sf-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  flex-shrink: 0;
}
.sf-dot--open {
  background: #22c55e;
}
.sf-dot--connecting {
  background: #f59e0b;
  animation: sf-pulse 1s infinite;
}
.sf-dot--error {
  background: #ef4444;
}

@keyframes sf-pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.35;
  }
}

.sf-row-topic {
  font-size: 0.7rem;
  font-family: var(--font-mono);
  color: var(--text-secondary, #6b7280);
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sf-row-value {
  font-size: 0.8rem;
  font-weight: 700;
  color: var(--text-primary, #111827);
  font-family: var(--font-mono);
  white-space: nowrap;
}
.sf-row-value--empty {
  color: var(--text-secondary, #9ca3af);
  font-weight: 400;
}

.sf-row-ts {
  font-size: 0.65rem;
  color: var(--text-secondary, #9ca3af);
  white-space: nowrap;
  flex-shrink: 0;
  width: 64px;
  text-align: right;
}

/* ── Cards ── */
.sf-cards {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
  gap: 0.5rem;
}

.sf-card {
  background: white;
  border: 1px solid var(--color-border, #e5e7eb);
  border-radius: var(--brand-radius);
  padding: 0.625rem 0.75rem;
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
}

.sf-card-header {
  display: flex;
  align-items: center;
  gap: 5px;
}

.sf-card-topic {
  font-size: 0.65rem;
  font-family: var(--font-mono);
  color: var(--text-secondary, #6b7280);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 1;
}

.sf-card-value {
  font-size: 1.35rem;
  font-weight: 700;
  color: var(--text-primary, #111827);
  font-family: var(--font-mono);
  line-height: 1.2;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.sf-card-value--empty {
  color: var(--text-secondary, #9ca3af);
  font-size: 1rem;
  font-weight: 400;
}

.sf-card-ts {
  font-size: 0.6rem;
  color: var(--text-secondary, #9ca3af);
}

/* ── Raw log ── */
.sf-log {
  max-height: 280px;
  overflow-y: auto;
  border: 1px solid var(--color-border, #e5e7eb);
  border-radius: var(--brand-radius);
  background: #0f172a;
  padding: 0.5rem;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.sf-log-empty {
  font-size: 0.7rem;
  color: #64748b;
  text-align: center;
  padding: 0.5rem 0;
  font-family: var(--font-mono);
}

.sf-log-row {
  display: flex;
  gap: 10px;
  font-family: var(--font-mono);
  font-size: 0.7rem;
  line-height: 1.5;
  overflow: hidden;
}

.sf-log-ts {
  color: #64748b;
  flex-shrink: 0;
  width: 72px;
}

.sf-log-topic {
  color: #38bdf8;
  flex-shrink: 0;
  max-width: 180px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sf-log-val {
  color: #e2e8f0;
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
