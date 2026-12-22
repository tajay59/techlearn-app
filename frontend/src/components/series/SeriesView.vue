<script setup lang="ts">
// The series page's content (PRD SER-1, SER-5): the project, then its parts
// in order. Published parts link to their tutorial; the others are listed as
// "coming soon" and can't be opened. Shared by the public page and the
// editor's preview, so editors review exactly what readers will see.
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import type { PublicSeries, SeriesPart } from '@/types/series'
import { formatMinutes, partsLabel } from '@/utils/seriesFormat'
import { useMediaUrl } from '@/composables/useMediaUrl'

const props = defineProps<{
  series: PublicSeries
  /** IDs of the tutorials this reader has finished. */
  done?: Set<string>
  /** The heading level of the title: 1 on its own page, 2 inside the editor. */
  headingLevel?: 1 | 2
}>()

const { mediaUrl } = useMediaUrl()
const cover = computed(() => mediaUrl(props.series.cover_asset_id))
const titleTag = computed(() => (props.headingLevel === 2 ? 'h2' : 'h1'))
const partTag = computed(() => (props.headingLevel === 2 ? 'h4' : 'h3'))
const sectionTag = computed(() => (props.headingLevel === 2 ? 'h3' : 'h2'))

const facts = computed(() => {
  const s = props.series
  const out: string[] = [partsLabel(s.parts.length)]
  const time = formatMinutes(s.total_minutes)
  if (time) out.push(time)
  if (s.difficulty) out.push(s.difficulty)
  return out
})

const isDone = (p: SeriesPart) => !!props.done?.has(p.tutorial_id)
const doneCount = computed(() => props.series.parts.filter(isDone).length)

// Where "Start" takes a reader: the first published part not finished yet.
const next = computed(() => props.series.parts.find(p => p.available && !isDone(p)) ?? null)
const comingSoon = computed(() => props.series.parts.filter(p => !p.available).length)
</script>

<template>
  <div>
    <!-- ── The project ──────────────────────────────────────────────────── -->
    <section class="bg-b-card border-b border-b-border">
      <div
        class="max-w-content mx-auto px-4 sm:px-5 md:px-7 pt-8 md:pt-12 pb-8 grid gap-8 series-head"
        :class="{ 'has-cover': cover }"
      >
        <div class="min-w-0">
          <component
            :is="titleTag"
            class="display text-[28px] md:text-[36px] leading-[1.12] font-semibold text-b-ink text-balance mb-3"
          >
            {{ series.title }}
          </component>
          <p
            v-if="series.summary"
            class="text-[16px] leading-[1.55] text-b-ink2 max-w-[640px] mb-5 text-pretty"
          >
            {{ series.summary }}
          </p>
          <p
            class="flex flex-wrap items-center gap-x-3 gap-y-1 font-mono text-[11px] text-b-muted mb-6"
          >
            <span class="sr-only">Series:</span>
            <template v-for="(f, i) in facts" :key="f">
              <span v-if="i" aria-hidden="true">·</span><span>{{ f }}</span>
            </template>
            <template v-if="series.track">
              <span aria-hidden="true">·</span>
              <RouterLink
                :to="`/search?track=${series.track.slug}`"
                class="text-b-ink2 underline underline-offset-2 decoration-1 hover:text-b-ink"
              >
                <span class="sr-only">Track: </span>{{ series.track.name }}
              </RouterLink>
            </template>
          </p>
          <div class="flex flex-wrap items-center gap-x-4 gap-y-2">
            <RouterLink
              v-if="next"
              :to="`/tutorial/${next.slug}`"
              class="series-primary text-white inline-flex items-center gap-2 px-[18px] h-10 rounded-brand text-[13.5px] font-semibold no-underline"
            >
              {{ doneCount ? 'Continue' : 'Start' }} with part {{ next.number }}
              <span aria-hidden="true">→</span>
            </RouterLink>
            <span v-if="done && doneCount" class="font-mono text-[11px] text-b-muted"
              >{{ doneCount }} of {{ series.parts.length }} done on this device or account</span
            >
            <span v-else-if="!next && comingSoon" class="text-[13.5px] text-b-muted"
              >The first part is coming soon.</span
            >
          </div>
        </div>
        <img
          v-if="cover"
          :src="cover"
          alt=""
          class="w-full aspect-[4/3] object-cover rounded-brand border border-b-border bg-b-surface2"
        />
      </div>
    </section>

    <!-- ── What you'll build ────────────────────────────────────────────── -->
    <section v-if="series.what_you_build" class="max-w-content mx-auto px-4 sm:px-5 md:px-7 pt-10">
      <div class="bg-b-mauve rounded-brand border border-b-border p-6 md:p-8 max-w-[760px]">
        <component :is="sectionTag" class="display text-[20px] font-semibold text-b-ink mb-2"
          >What you’ll build</component
        >
        <p class="text-[14px] leading-[1.6] text-b-ink text-pretty whitespace-pre-line">
          {{ series.what_you_build }}
        </p>
      </div>
    </section>

    <!-- ── The parts, in order ──────────────────────────────────────────── -->
    <section
      class="max-w-content mx-auto px-4 sm:px-5 md:px-7 pt-10 pb-14"
      aria-labelledby="series-parts-heading"
    >
      <component
        :is="sectionTag"
        id="series-parts-heading"
        class="display text-[24px] md:text-[28px] font-semibold text-b-ink mb-1"
        >The parts</component
      >
      <p class="text-[14px] text-b-muted mb-5 max-w-[640px]">
        Follow them in order, or open any published part on its own.
      </p>
      <ol
        class="border border-b-border rounded-brand bg-b-card divide-y divide-b-border max-w-[860px]"
      >
        <li
          v-for="p in series.parts"
          :key="p.tutorial_id"
          class="flex items-start gap-4 px-4 py-3.5 sm:px-5"
        >
          <span
            class="font-mono text-[11px] text-b-muted pt-[3px] w-6 shrink-0"
            aria-hidden="true"
            >{{ String(p.number).padStart(2, '0') }}</span
          >
          <div class="flex-1 min-w-0">
            <component :is="partTag" class="text-[15px] font-semibold leading-snug text-b-ink">
              <span class="sr-only">Part {{ p.number }}: </span>
              <RouterLink
                v-if="p.available && p.slug"
                :to="`/tutorial/${p.slug}`"
                class="text-b-ink underline-offset-2 decoration-1 hover:underline"
                >{{ p.title }}</RouterLink
              >
              <span v-else class="text-b-ink2">{{ p.title }}</span>
            </component>
            <p class="mt-1 flex flex-wrap gap-x-3 font-mono text-[11px] text-b-muted">
              <span v-if="p.read_time_minutes">{{ formatMinutes(p.read_time_minutes) }}</span>
              <span v-if="!p.available">Coming soon</span>
            </p>
          </div>
          <span
            v-if="isDone(p)"
            class="shrink-0 inline-flex items-center gap-1 font-mono text-[11px] text-b-ink2 pt-[2px]"
          >
            <AppIcon icon="check_circle" class="text-[14px]" aria-hidden="true" />Done
          </span>
        </li>
      </ol>
    </section>
  </div>
</template>

<style scoped>
@media (min-width: 960px) {
  .series-head.has-cover {
    grid-template-columns: minmax(0, 1fr) 360px;
    align-items: start;
  }
}
.series-primary {
  background: var(--brand-primary);
}
.series-primary:focus-visible {
  outline: 2px solid var(--b-ink);
  outline-offset: 2px;
}
</style>
