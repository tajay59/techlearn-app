<script setup lang="ts">
// A brand colour's contrast, measured and in words, and the nearest shade that
// passes when it doesn't (design brief DD-2, DD-9).
import type { Measured } from '@/utils/brandTheme'

defineProps<{
  colour: string
  checks: Measured[]
  /** The same hue, just dark (or light) enough. */
  nearest: string
  too: 'light' | 'dark'
}>()
defineEmits<{ use: [colour: string] }>()

/** Rounded down, so a colour just short of 4.5 never reads as 4.5. */
const ratio = (n: number) => `${(Math.floor(n * 100) / 100).toFixed(2)}:1`
</script>

<template>
  <div class="rounded-brand border border-b-border bg-b-surface text-b-ink text-[13px]">
    <div class="flex flex-wrap items-center gap-x-4 gap-y-2 p-3">
      <span
        class="px-3 py-1.5 rounded-brand font-semibold text-brand-on"
        :style="{ background: colour }"
        >Start tutorial</span
      >
      <span class="font-semibold underline underline-offset-2" :style="{ color: colour }"
        >Browse all tutorials</span
      >
      <span class="font-mono text-[12px] text-b-muted">{{ colour }}</span>
    </div>
    <dl class="border-t border-b-border px-3 py-2 grid grid-cols-[1fr_auto_auto] gap-x-3 gap-y-1">
      <div v-for="c in checks" :key="c.what" class="contents">
        <dt class="text-b-ink2">{{ c.what }}</dt>
        <dd class="font-mono text-[12px] leading-5 tabular-nums text-right">
          {{ ratio(c.ratio) }}
        </dd>
        <dd
          class="flex items-center gap-1 self-start whitespace-nowrap font-medium"
          :class="c.ok ? 'text-st-success' : 'text-st-danger'"
        >
          <AppIcon :icon="c.ok ? 'check' : 'close'" size="16" />{{ c.ok ? 'Passes' : 'Too low' }}
        </dd>
      </div>
    </dl>
    <div
      v-if="nearest !== colour"
      class="border-t border-b-border p-3 flex flex-wrap items-center gap-3"
      role="alert"
    >
      <p class="flex-1 min-w-[200px]">
        This colour is too {{ too }} to read: both need 4.5:1. The nearest shade that passes is
        <span class="font-mono text-[12px]">{{ nearest }}</span>.
      </p>
      <button type="button" class="use" @click="$emit('use', nearest)">
        <span class="w-4 h-4 rounded-chip" :style="{ background: nearest }" />Use this shade
      </button>
    </div>
  </div>
</template>

<style scoped>
.use {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-height: 36px;
  padding: 0 12px;
  border: 1px solid var(--b-border-2);
  border-radius: var(--brand-radius);
  background: var(--b-card);
  font-weight: 600;
}
.use:hover {
  border-color: var(--b-ink-2);
}
.use:focus-visible {
  outline: 2px solid var(--b-ink);
  outline-offset: 2px;
}
</style>
