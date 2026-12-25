<script setup lang="ts">
import { computed } from 'vue'

type ConnStatus = 'open' | 'connecting' | 'closed' | 'error'

const props = defineProps<{
  statuses: ConnStatus[]
  topics: string[]
  labels?: (string | undefined)[]
  colors?: (string | undefined)[]
  exhausted?: boolean
  lastAt?: number | null // when the newest value shown was sent
  onReconnect?: () => void
}>()

const composite = computed<ConnStatus>(() => {
  if (props.statuses.every(s => s === 'open')) return 'open'
  if (props.statuses.some(s => s === 'connecting')) return 'connecting'
  return 'error'
})

// In words too: the dot's colour is never the only signal (design brief 8.1).
const LOOK: Record<ConnStatus, { dot: string; word: string }> = {
  open: { dot: 'bg-st-success', word: 'live' },
  connecting: { dot: 'bg-st-warning motion-safe:animate-pulse', word: 'connecting…' },
  closed: { dot: 'bg-st-danger', word: 'disconnected' },
  error: { dot: 'bg-st-danger', word: 'disconnected' },
}

const lost = computed(() => composite.value !== 'open' && !!props.lastAt)

const text = computed(() => {
  if (!lost.value || !props.lastAt) return LOOK[composite.value].word
  const at = new Date(props.lastAt).toLocaleString('en-GB', {
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  })
  return `connection lost, last value from ${at}`
})

const multi = computed(() => props.topics.length > 1)
</script>

<template>
  <div
    class="flex min-h-10 w-full flex-wrap items-center gap-x-3 gap-y-1 border-b border-b-border bg-b-surface px-4 py-1.5 font-mono text-[12px] text-b-muted"
  >
    <span class="flex min-w-0 items-center gap-2 text-b-ink2">
      <span class="size-2 shrink-0 rounded-full" :class="LOOK[composite].dot" />
      {{ text }}
    </span>

    <!-- Only a loss is read out: a page can hold many of these blocks -->
    <span class="sr-only" role="status">{{ lost ? 'Connection lost' : '' }}</span>

    <span v-if="!multi" class="ml-auto min-w-0 truncate">{{ topics[0] ?? '' }}</span>

    <span v-else class="ml-auto flex min-w-0 flex-wrap justify-end gap-x-3 gap-y-1">
      <span v-for="(topic, i) in topics" :key="topic" class="flex min-w-0 items-center gap-1.5">
        <span
          v-if="colors?.[i]"
          class="size-2 shrink-0 rounded-full"
          :style="{ background: colors[i] }"
        />
        <span class="truncate">{{ labels?.[i] || topic }}</span>
      </span>
    </span>

    <button
      v-if="exhausted && onReconnect"
      type="button"
      class="btn btn-sm font-sans"
      @click="onReconnect"
    >
      Reconnect
    </button>
  </div>
</template>
