<template>
  <RouterLink
    :to="`/tutorial/${tutorial.slug}`"
    :aria-labelledby="`${uid}-title`"
    :aria-describedby="`${uid}-facts`"
    class="group bg-b-card border border-b-border rounded-brand p-4 flex flex-col gap-2 text-b-ink no-underline hover:border-b-border2 hover:shadow-sm transition-[border-color,box-shadow]"
  >
    <h3
      :id="`${uid}-title`"
      class="display text-[16px] font-semibold leading-snug text-b-ink text-balance line-clamp-2 group-hover:underline underline-offset-2 decoration-1"
    >
      {{ tutorial.title }}
    </h3>
    <p class="text-[13px] text-b-muted leading-relaxed line-clamp-2" style="text-wrap: pretty">
      {{ tutorial.description }}
    </p>
    <!-- Track on one line, facts on the next, so every card's footer has the same height -->
    <div
      :id="`${uid}-facts`"
      class="mt-auto pt-2.5 border-t border-b-border flex flex-col gap-1.5 font-mono text-[11px] text-b-muted"
    >
      <div class="flex items-center gap-2 min-w-0">
        <span
          class="min-w-0 truncate px-1.5 py-0.5 rounded-sm bg-b-surface2 text-b-ink2"
          :class="{ invisible: !tutorial.category }"
          >{{ tutorial.category || '—' }}</span
        >
        <span v-if="date" class="ml-auto shrink-0 whitespace-nowrap">{{ date }}</span>
      </div>
      <span class="whitespace-nowrap truncate">{{ facts }}</span>
    </div>
  </RouterLink>
</template>

<script setup lang="ts">
// One tutorial in a list: what it is, then the facts a reader chooses by
// (track, length, difficulty, date), all of them real.
import { computed, useId } from 'vue'
import { RouterLink } from 'vue-router'
import type { Tutorial } from '@/types/tutorial'

const props = defineProps<{ tutorial: Tutorial; showDate?: boolean }>()

// A screen reader names the link by its title and adds the facts; the summary
// stays readable in the page without being read out at every Tab.
const uid = useId()

const facts = computed(() => {
  const t = props.tutorial
  const parts: string[] = []
  if (t.metadata?.read_time_minutes) parts.push(`${t.metadata.read_time_minutes} min`)
  if (t.metadata?.difficulty) parts.push(t.metadata.difficulty)
  return parts.join(' · ')
})

const date = computed(() =>
  props.showDate && props.tutorial.published_at
    ? new Date(props.tutorial.published_at).toLocaleDateString('en-GB', {
        day: 'numeric',
        month: 'short',
      })
    : '',
)
</script>

<style scoped>
.line-clamp-2 {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
</style>
