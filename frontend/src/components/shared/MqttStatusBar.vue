<script setup lang="ts">
import { computed } from 'vue'

type ConnStatus = 'open' | 'connecting' | 'closed' | 'error'

const props = defineProps<{
  statuses: ConnStatus[]
  topics: string[]
  labels?: (string | undefined)[]
  colors?: (string | undefined)[]
  exhausted?: boolean
  onReconnect?: () => void
}>()

const composite = computed<ConnStatus>(() => {
  if (props.statuses.every(s => s === 'open')) return 'open'
  if (props.statuses.some(s => s === 'connecting')) return 'connecting'
  return 'error'
})

const multi = computed(() => props.topics.length > 1)
</script>

<template>
  <div class="msb-root">
    <!-- Status dot -->
    <span
      class="msb-dot"
      :class="{
        'msb-dot--open':       composite === 'open',
        'msb-dot--connecting': composite === 'connecting',
        'msb-dot--error':      composite === 'error' || composite === 'closed',
      }"
    />

    <!-- Single topic: plain monospace string -->
    <span v-if="!multi" class="msb-topic">{{ topics[0] ?? '' }}</span>

    <!-- Multi-topic: color pills -->
    <div v-else class="msb-pills">
      <span
        v-for="(topic, i) in topics"
        :key="topic"
        class="msb-pill"
      >
        <span
          v-if="colors?.[i]"
          class="msb-pill-dot"
          :style="{ background: colors[i] }"
        />
        <span class="msb-pill-text">{{ labels?.[i] || topic }}</span>
      </span>
    </div>

    <!-- Reconnect button when exhausted -->
    <button
      v-if="exhausted && onReconnect"
      class="msb-reconnect"
      @click="onReconnect"
    >
      Reconnect
    </button>
  </div>
</template>

<style scoped>
.msb-root {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.msb-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}
.msb-dot--open       { background: #22c55e; }
.msb-dot--connecting { background: #f59e0b; animation: msb-pulse 1s infinite; }
.msb-dot--error      { background: #ef4444; }

@keyframes msb-pulse {
  0%, 100% { opacity: 1; }
  50%       { opacity: 0.4; }
}

.msb-topic {
  font-size: 0.7rem;
  color: var(--text-secondary, #6b7280);
  font-family: monospace;
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.msb-pills {
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
  flex: 1;
}

.msb-pill {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  background: #f3f4f6;
  border-radius: 999px;
  padding: 1px 7px 1px 4px;
  font-size: 0.65rem;
  color: var(--text-secondary, #6b7280);
  max-width: 120px;
  overflow: hidden;
}

.msb-pill-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  flex-shrink: 0;
}

.msb-pill-text {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-family: monospace;
}

.msb-reconnect {
  margin-left: auto;
  font-size: 0.65rem;
  font-weight: 600;
  color: #ef4444;
  background: #fee2e2;
  border: none;
  border-radius: 4px;
  padding: 2px 8px;
  cursor: pointer;
  transition: background 0.15s;
}
.msb-reconnect:hover { background: #fecaca; }
</style>
