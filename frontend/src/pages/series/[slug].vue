<script setup lang="ts">
// A series page (PRD SER-1, SER-5): the published version only. The parts a
// reader has finished are marked from this device's progress, and the
// account's when signed in (SER-3).
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import api from '@/composables/useApi'
import { seriesSlug } from '@/utils/seriesUrl'
import { useAuthStore } from '@/stores/auth'
import { setPageMeta } from '@/utils/pageMeta'
import { finishedTutorials } from '@/utils/seriesProgress'
import type { PublicSeries } from '@/types/series'
import SiteNav from '@/components/SiteNav.vue'
import SiteFooter from '@/components/SiteFooter.vue'
import PageNotFound from '@/components/PageNotFound.vue'
import SeriesView from '@/components/series/SeriesView.vue'

const route = useRoute('/series/[slug]')
const auth = useAuthStore()

const series = ref<PublicSeries | null>(null)
const done = ref<Set<string>>(new Set())
const loading = ref(true)
const notFound = ref(false)
const failed = ref(false)

async function load() {
  loading.value = true
  failed.value = false
  try {
    const slug = seriesSlug(route.params.slug)
    if (!slug) {
      notFound.value = true
      return
    }
    const res = await api.get<PublicSeries>(`/series/by-slug/${slug}`)
    series.value = res.data
    setPageMeta(`${res.data.title} · techlearn`, res.data.summary || undefined)
    done.value = await finishedTutorials(auth.isAuthenticated)
  } catch (err: unknown) {
    const status = (err as { response?: { status?: number } }).response?.status
    if (status === 404) notFound.value = true
    else failed.value = true
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <PageNotFound v-if="notFound" :path="route.path" />
  <div v-else class="min-h-screen bg-b-surface font-sans text-b-ink">
    <SiteNav />

    <div
      v-if="loading"
      class="max-w-content mx-auto px-4 sm:px-5 md:px-7 py-12"
      aria-busy="true"
      aria-label="Loading the series"
    >
      <div class="h-9 w-3/4 max-w-[560px] rounded bg-b-surface2 animate-pulse mb-4" />
      <div class="h-4 w-full max-w-[640px] rounded bg-b-surface2 animate-pulse mb-2" />
      <div class="h-4 w-2/3 max-w-[420px] rounded bg-b-surface2 animate-pulse mb-10" />
      <div
        v-for="n in 4"
        :key="n"
        class="h-14 max-w-[860px] rounded-brand bg-b-surface2 animate-pulse mb-2"
      />
    </div>

    <section
      v-else-if="failed"
      role="alert"
      class="max-w-content mx-auto px-4 sm:px-5 md:px-7 py-16"
    >
      <h1 class="display text-[28px] font-semibold text-b-ink mb-2">
        The series couldn’t be loaded
      </h1>
      <p class="text-[14px] text-b-muted mb-5">Check your connection and try again.</p>
      <button
        type="button"
        class="px-[18px] h-10 rounded-brand border border-b-border bg-b-card text-[13.5px] font-semibold text-b-ink hover:bg-b-surface"
        @click="load"
      >
        Try again
      </button>
    </section>

    <SeriesView v-else-if="series" :series="series" :done="done" />

    <SiteFooter />
  </div>
</template>

<style scoped>
@keyframes pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.45;
  }
}
.animate-pulse {
  animation: pulse 1.5s ease-in-out infinite;
}
@media (prefers-reduced-motion: reduce) {
  .animate-pulse {
    animation: none;
  }
}
</style>
