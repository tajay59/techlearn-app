<script setup lang="ts">
defineProps<{
  variant?: string
  badge?: string
  subtitle?: string
  body?: string
  bgOverride?: string
}>()

const VARIANT_MAP: Record<string, { dot: string; pill: string; pillText: string; border: string }> = {
  note:      { dot: '#60a5fa', pill: '#dbeafe', pillText: '#1e40af', border: '#e5e7eb' },
  warning:   { dot: '#f59e0b', pill: '#fef3c7', pillText: '#92400e', border: '#e5e7eb' },
  tip:       { dot: '#34d399', pill: '#d1fae5', pillText: '#065f46', border: '#e5e7eb' },
  important: { dot: '#f87171', pill: '#fee2e2', pillText: '#991b1b', border: '#e5e7eb' },
}

function colors(variant?: string) {
  return VARIANT_MAP[variant ?? 'note'] ?? VARIANT_MAP.note
}
</script>

<template>
  <div
    class="rounded-lg border overflow-hidden"
    :style="{ borderColor: colors(variant).border, backgroundColor: bgOverride ?? '#ffffff' }"
  >
    <!-- Top line: bullet · badge · subtitle -->
    <div
      class="flex items-center gap-2 px-4 py-2.5 border-b"
      :style="{ borderBottomColor: colors(variant).border }"
    >
      <span
        class="w-1.5 h-1.5 rounded-full shrink-0"
        :style="{ backgroundColor: colors(variant).dot }"
      />
      <span
        class="text-[10px] font-bold tracking-widest uppercase px-2 py-0.5 rounded"
        :style="{ backgroundColor: colors(variant).pill, color: colors(variant).pillText }"
      >{{ badge || (variant ? variant.toUpperCase() : 'NOTE') }}</span>
      <span
        v-if="subtitle"
        class="text-xs text-gray-400"
      >{{ subtitle }}</span>
    </div>

    <!-- Body -->
    <div class="px-4 py-3 text-sm text-gray-700 leading-relaxed">
      {{ body }}
    </div>
  </div>
</template>
