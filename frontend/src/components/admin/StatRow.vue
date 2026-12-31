<script setup lang="ts">
// A few numbers side by side, divided by hairlines. A number that isn't there
// yet is a dash, never a zero.
defineProps<{
  items: {
    label: string
    value: string | number | null | undefined
    note?: string
    /** How it went lately: a small line after the number. */
    spark?: number[]
  }[]
}>()

function line(data: number[]): string {
  const max = Math.max(...data, 1)
  return data.map((v, i) => `${(i / (data.length - 1)) * 80},${24 - (v / max) * 24}`).join(' ')
}
</script>

<template>
  <dl
    class="panel grid grid-cols-2 gap-px overflow-hidden !bg-b-border lg:auto-cols-fr lg:grid-flow-col lg:grid-cols-none"
  >
    <div
      v-for="item in items"
      :key="item.label"
      class="flex flex-col bg-b-card px-4 py-3.5 last:odd:col-span-2 lg:last:odd:col-span-1"
    >
      <dt class="text-[13px] text-b-muted">{{ item.label }}</dt>
      <dd
        class="mt-1 flex items-center justify-between gap-3 font-mono text-[22px] font-medium leading-7 tabular-nums text-b-ink"
      >
        {{ item.value ?? '—' }}
        <svg
          v-if="item.spark && item.spark.length > 1"
          class="h-6 w-20 min-w-0 overflow-visible"
          viewBox="0 0 80 24"
          preserveAspectRatio="none"
          aria-hidden="true"
        >
          <polyline
            :points="line(item.spark)"
            fill="none"
            class="stroke-brand"
            stroke-width="1.5"
            stroke-linejoin="round"
            vector-effect="non-scaling-stroke"
          />
        </svg>
      </dd>
      <dd v-if="item.note" class="mt-0.5 text-[12.5px] text-b-muted">{{ item.note }}</dd>
    </div>
  </dl>
</template>
