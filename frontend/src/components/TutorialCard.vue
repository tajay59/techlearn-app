<template>
  <RouterLink
    :to="`/tutorial/${tutorial.slug}`"
    class="group bg-b-card border border-b-border rounded-brand p-4 flex flex-col gap-2 text-b-ink no-underline hover:border-b-border2 hover:shadow-sm transition-[border-color,box-shadow]"
  >
    <h3 class="display text-[16px] font-semibold leading-snug text-b-ink text-balance line-clamp-2 group-hover:underline underline-offset-2 decoration-1">{{ tutorial.title }}</h3>
    <p class="text-[13px] text-b-muted leading-relaxed line-clamp-2" style="text-wrap: pretty;">{{ tutorial.description }}</p>
    <div class="mt-auto pt-2.5 border-t border-b-border flex flex-wrap items-center gap-x-2 gap-y-1.5 font-mono text-[11px] text-b-muted">
      <span v-if="tutorial.category" class="px-1.5 py-0.5 rounded-sm bg-b-surface2 text-b-ink2">{{ tutorial.category }}</span>
      <span>{{ facts }}</span>
    </div>
  </RouterLink>
</template>

<script setup lang="ts">
// One tutorial in a list: what it is, then the facts a reader chooses by
// (track, length, difficulty, date), all of them real.
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import type { Tutorial } from '@/types/tutorial'

const props = defineProps<{ tutorial: Tutorial; showDate?: boolean }>()

const facts = computed(() => {
  const t = props.tutorial
  const parts: string[] = []
  if (t.metadata?.read_time_minutes) parts.push(`${t.metadata.read_time_minutes} min`)
  if (t.metadata?.difficulty) parts.push(t.metadata.difficulty)
  if (props.showDate && t.published_at) {
    parts.push(new Date(t.published_at).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' }))
  }
  return parts.join(' · ')
})
</script>

<style scoped>
.line-clamp-2 { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
</style>
