<script setup lang="ts">
// A state in a table: a dot in the status colour, and always the word too.
defineProps<{ tone: 'ok' | 'warn' | 'bad' | 'info' | 'off'; text: string }>()

const DOT = {
  ok: 'bg-st-success',
  warn: 'bg-st-warning',
  bad: 'bg-st-danger',
  info: 'bg-st-info',
  off: 'border border-b-subtle',
}
</script>

<template>
  <span class="inline-flex items-center gap-2 text-b-ink2">
    <span class="size-2 shrink-0 rounded-full" :class="DOT[tone]" />
    <span class="whitespace-nowrap">{{ text }}</span>
  </span>
</template>
