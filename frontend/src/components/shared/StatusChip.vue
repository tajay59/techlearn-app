<script setup lang="ts">
// Where a tutorial or series is in its workflow: a lowercase mono chip (design brief 6).
import { computed } from 'vue'

const props = defineProps<{ status: string }>()

const LOOK: Record<string, string> = {
  draft: 'bg-b-surface2 text-b-ink2',
  in_review: 'bg-st-warning-tint text-st-warning',
  approved: 'bg-st-info-tint text-st-info',
  published: 'bg-st-success-tint text-st-success',
  archived: 'border-b-border bg-b-surface text-b-muted',
}
const look = computed(() => LOOK[props.status] ?? LOOK.draft)
</script>

<template>
  <span
    class="inline-flex h-[22px] items-center whitespace-nowrap rounded-chip border border-transparent px-2 font-mono text-[11px] font-medium"
    :class="look"
    >{{ status.replace('_', ' ') }}</span
  >
</template>
