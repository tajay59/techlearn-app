<script setup lang="ts">
// One published series in a list (PRD SER-4): marked as a series, with its
// number of parts, so readers tell it from a single tutorial.
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import type { SeriesCardData } from '@/types/series'
import { partsLabel } from '@/utils/seriesFormat'

const props = defineProps<{ series: SeriesCardData }>()

const facts = computed(() => {
  const out = [partsLabel(props.series.tutorial_count)]
  if (props.series.difficulty) out.push(props.series.difficulty)
  return out.join(' · ')
})
</script>

<template>
  <RouterLink
    :to="`/series/${series.slug}`"
    class="group bg-b-card border border-b-border rounded-brand p-4 flex flex-col gap-2 text-b-ink no-underline hover:border-b-border2 hover:shadow-sm transition-[border-color,box-shadow] series-card"
  >
    <h3
      class="display text-[16px] font-semibold leading-snug text-b-ink text-balance line-clamp-2 group-hover:underline underline-offset-2 decoration-1"
    >
      <span class="sr-only">Series: </span>{{ series.title }}
    </h3>
    <p class="text-[13px] text-b-muted leading-relaxed line-clamp-2" style="text-wrap: pretty">
      {{ series.summary }}
    </p>
    <div
      class="mt-auto pt-2.5 border-t border-b-border flex flex-col gap-1.5 font-mono text-[11px] text-b-muted"
    >
      <div class="flex items-center gap-2 min-w-0">
        <span
          class="shrink-0 inline-flex items-center gap-1 px-1.5 py-0.5 rounded-sm bg-b-surface2 text-b-ink2"
          aria-hidden="true"
        >
          <AppIcon icon="stacks" class="text-[12px]" />Series
        </span>
        <span v-if="series.category" class="min-w-0 truncate">{{ series.category }}</span>
      </div>
      <span class="whitespace-nowrap truncate">{{ facts }}</span>
    </div>
  </RouterLink>
</template>

<style scoped>
.line-clamp-2 {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.series-card:focus-visible {
  outline: 2px solid var(--b-ink);
  outline-offset: 2px;
}
</style>
