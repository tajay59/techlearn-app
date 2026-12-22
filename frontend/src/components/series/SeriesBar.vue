<script setup lang="ts">
// A tutorial's place in its series (PRD SER-2, SER-3): "Part 2 of 5", a link
// to the series page, the previous and next parts, and the earlier published
// parts this reader hasn't finished. Order is guidance: nothing is locked.
// `placement="top"` sits above the tutorial; "bottom" is the previous/next
// pair after it.
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import type { PublicSeries } from '@/types/series'

const props = defineProps<{
  series: PublicSeries
  tutorialId: string
  done: Set<string>
  placement: 'top' | 'bottom'
}>()

const index = computed(() => props.series.parts.findIndex(p => p.tutorial_id === props.tutorialId))
const here = computed(() => props.series.parts[index.value] ?? null)
const prev = computed(() => (index.value > 0 ? props.series.parts[index.value - 1] : null))
const next = computed(() => props.series.parts[index.value + 1] ?? null)
const unfinished = computed(() =>
  props.series.parts
    .slice(0, Math.max(0, index.value))
    .filter(p => p.available && !props.done.has(p.tutorial_id)),
)
</script>

<template>
  <!-- ── Above the tutorial ───────────────────────────────────────────── -->
  <aside
    v-if="here && placement === 'top'"
    class="series-bar bg-b-surface border-b border-b-border"
    aria-label="Series"
  >
    <div class="max-w-4xl mx-auto px-6 py-3 flex flex-col gap-1.5">
      <p class="flex flex-wrap items-baseline gap-x-2 text-[13px] text-b-ink2">
        <span class="font-mono text-[11px] text-b-muted"
          >Part {{ here.number }} of {{ series.parts.length }}</span
        >
        <span aria-hidden="true" class="text-b-muted">·</span>
        <RouterLink
          :to="`/series/${series.slug}`"
          class="font-semibold text-b-ink underline underline-offset-2 decoration-1 hover:decoration-2"
        >
          <span class="sr-only">Series: </span>{{ series.title }}
        </RouterLink>
      </p>
      <p v-if="unfinished.length" class="text-[13px] text-b-muted">
        You haven’t finished
        <template v-for="(p, i) in unfinished" :key="p.tutorial_id"
          ><template v-if="i">{{ i === unfinished.length - 1 ? ' and ' : ', ' }}</template
          ><RouterLink
            :to="`/tutorial/${p.slug}`"
            class="text-b-ink2 underline underline-offset-2 decoration-1 hover:text-b-ink"
            >part {{ p.number }}<span class="sr-only">, {{ p.title }}</span></RouterLink
          ></template
        >
        yet. You can still read on here.
      </p>
    </div>
  </aside>

  <!-- ── After the tutorial ───────────────────────────────────────────── -->
  <nav
    v-else-if="here"
    class="series-pager grid gap-3 sm:grid-cols-2 text-left"
    :aria-label="`${series.title}: previous and next parts`"
  >
    <component
      :is="prev?.available && prev.slug ? RouterLink : 'div'"
      v-if="prev"
      v-bind="prev.available && prev.slug ? { to: `/tutorial/${prev.slug}` } : {}"
      class="pager-cell border border-b-border rounded-brand bg-b-card px-4 py-3 no-underline"
      :class="{ 'pager-link': prev.available }"
    >
      <span class="block font-mono text-[11px] text-b-muted mb-1"
        >← Previous · part {{ prev.number }}{{ prev.available ? '' : ' · coming soon' }}</span
      >
      <span class="block text-[14px] font-semibold text-b-ink leading-snug">{{ prev.title }}</span>
    </component>
    <span v-else class="hidden sm:block" />
    <component
      :is="next?.available && next.slug ? RouterLink : 'div'"
      v-if="next"
      v-bind="next.available && next.slug ? { to: `/tutorial/${next.slug}` } : {}"
      class="pager-cell border border-b-border rounded-brand bg-b-card px-4 py-3 no-underline sm:text-right"
      :class="{ 'pager-link': next.available }"
    >
      <span class="block font-mono text-[11px] text-b-muted mb-1"
        >Next · part {{ next.number }}{{ next.available ? '' : ' · coming soon' }}
        {{ next.available ? '→' : '' }}</span
      >
      <span
        class="block text-[14px] font-semibold leading-snug"
        :class="next.available ? 'text-b-ink' : 'text-b-ink2'"
        >{{ next.title }}</span
      >
    </component>
    <RouterLink
      v-else
      :to="`/series/${series.slug}`"
      class="pager-cell pager-link border border-b-border rounded-brand bg-b-card px-4 py-3 no-underline sm:text-right"
    >
      <span class="block font-mono text-[11px] text-b-muted mb-1"
        >Last part · back to the series</span
      >
      <span class="block text-[14px] font-semibold text-b-ink leading-snug">{{
        series.title
      }}</span>
    </RouterLink>
  </nav>
</template>

<style scoped>
.pager-link {
  transition: border-color 0.15s;
}
.pager-link:hover {
  border-color: var(--b-border-2);
}
.pager-link:hover span:last-child {
  text-decoration: underline;
  text-underline-offset: 2px;
}
.pager-link:focus-visible {
  outline: 2px solid var(--b-ink);
  outline-offset: 2px;
}
</style>
