<script setup lang="ts">
import { ref, watch, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '@/composables/useApi'
import type { Tutorial } from '@/types/tutorial'
import { setPageMeta } from '@/utils/pageMeta'
import SeriesCard from '@/components/series/SeriesCard.vue'
import type { SeriesCardData } from '@/types/series'

interface SearchResult extends Tutorial {
  score?: number
}

const route = useRoute()
const router = useRouter()

// ── Filter state — kept in sync with URL query params ────────────────────────
const inputValue = ref((route.query.q as string) ?? '')
const query = ref(inputValue.value)
const category = ref((route.query.category as string) ?? '')
const difficulty = ref((route.query.difficulty as string) ?? '')
const selectedTags = ref<string[]>(
  route.query.tags ? (route.query.tags as string).split(',').filter(Boolean) : [],
)

// ── Catalogue data ───────────────────────────────────────────────────────────
const results = ref<SearchResult[]>([])
// Matching series, on the first page only (PRD SER-4)
const seriesResults = ref<SeriesCardData[]>([])
const total = ref(0)
// The server stops counting at 1,000 matches (roadmap P1-25).
const totalCapped = ref(false)
// The server answers 503 when too many searches run at once (roadmap P1-25).
const busy = ref(false)
const failed = ref(false)
const page = ref(Number(route.query.page ?? 1))
const perPage = 20
const loading = ref(!!route.query.track)

const categories = ref<string[]>([])
const allTags = ref<string[]>([])

// A link can name a track by its slug (the home page's track cards do). Search
// filters by category, which is the track's name, so the slug is swapped for it.
async function openTrack(slug: string) {
  loading.value = true
  let name = slug
  try {
    const { data } = await api.get<{ name: string; slug: string }[]>('/tracks')
    name = data.find(t => t.slug === slug)?.name ?? slug
  } catch {
    /* the slug itself is the best guess left */
  }
  if (route.query.track !== slug) return // the reader has moved on
  // Tutorials may spell the track's name with other capitals; the filter is exact.
  const { track: _track, ...rest } = route.query
  const cat = categories.value.find(c => c.toLowerCase() === name.toLowerCase()) ?? name
  await router.replace({ path: '/search', query: { ...rest, category: cat } })
}

let filtersReady = false

// ── Load filter options once ─────────────────────────────────────────────────
onMounted(async () => {
  setPageMeta('Search · techlearn')
  try {
    const res = await api.get<{ data: Tutorial[] }>('/tutorials/published', {
      params: { per_page: 100 },
    })
    const tuts = res.data.data ?? []
    const catSet = new Set<string>()
    const tagSet = new Set<string>()
    tuts.forEach(t => {
      if (t.category) catSet.add(t.category)
      t.tags?.forEach(tag => tagSet.add(tag))
    })
    categories.value = [...catSet].sort()
    allTags.value = [...tagSet].sort()
  } catch {
    /* ignore — filters just won't appear */
  }

  filtersReady = true
  if (route.query.track) openTrack(route.query.track as string)
  else if (query.value || category.value || difficulty.value || selectedTags.value.length)
    doSearch()
})

// ── Sync URL → state ─────────────────────────────────────────────────────────
watch(
  () => route.query,
  q => {
    if (route.path !== '/search') return // leaving the page
    if (q.track) {
      if (filtersReady) openTrack(q.track as string)
      return
    }
    inputValue.value = (q.q as string) ?? ''
    query.value = inputValue.value
    category.value = (q.category as string) ?? ''
    difficulty.value = (q.difficulty as string) ?? ''
    selectedTags.value = q.tags ? (q.tags as string).split(',').filter(Boolean) : []
    page.value = Number(q.page ?? 1)
    doSearch()
  },
)

// ── Search ───────────────────────────────────────────────────────────────────
async function doSearch() {
  const hasFilters =
    query.value.trim() || category.value || difficulty.value || selectedTags.value.length
  if (!hasFilters) {
    results.value = []
    seriesResults.value = []
    total.value = 0
    return
  }

  loading.value = true
  busy.value = false
  failed.value = false
  try {
    const params: Record<string, string | number> = { page: page.value, per_page: perPage }
    if (query.value.trim()) params.q = query.value.trim()
    if (category.value) params.category = category.value
    if (difficulty.value) params.difficulty = difficulty.value
    if (selectedTags.value.length) params.tags = selectedTags.value.join(',')

    const res = await api.get<{
      data: SearchResult[]
      series?: SeriesCardData[]
      meta: { total: number; total_capped?: boolean }
    }>('/search', { params })
    results.value = res.data.data
    seriesResults.value = res.data.series ?? []
    total.value = res.data.meta.total
    totalCapped.value = res.data.meta.total_capped ?? false
  } catch (err: any) {
    results.value = []
    seriesResults.value = []
    total.value = 0
    totalCapped.value = false
    busy.value = err?.response?.status === 503
    failed.value = !busy.value
  } finally {
    loading.value = false
  }
}

function pushQuery() {
  const q: Record<string, string> = {}
  if (inputValue.value.trim()) q.q = inputValue.value.trim()
  if (category.value) q.category = category.value
  if (difficulty.value) q.difficulty = difficulty.value
  if (selectedTags.value.length) q.tags = selectedTags.value.join(',')
  q.page = '1'
  router.push({ path: '/search', query: q })
}

function submitSearch() {
  if (
    !inputValue.value.trim() &&
    !category.value &&
    !difficulty.value &&
    !selectedTags.value.length
  )
    return
  pushQuery()
}

function setCategory(cat: string) {
  category.value = category.value === cat ? '' : cat
  pushQuery()
}

function setDifficulty(d: string) {
  difficulty.value = difficulty.value === d ? '' : d
  pushQuery()
}

function toggleTag(tag: string) {
  const idx = selectedTags.value.indexOf(tag)
  if (idx >= 0) selectedTags.value.splice(idx, 1)
  else selectedTags.value.push(tag)
  pushQuery()
}

function clearAll() {
  inputValue.value = ''
  category.value = ''
  difficulty.value = ''
  selectedTags.value = []
  router.push({ path: '/search' })
}

function changePage(n: number) {
  page.value = n
  const q: Record<string, string> = { ...(route.query as Record<string, string>), page: String(n) }
  router.push({ path: '/search', query: q })
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

const totalPages = computed(() => Math.ceil(total.value / perPage))

// Only a track is chosen, and nothing is published in it
const emptyTrack = computed(
  () =>
    !!category.value &&
    !query.value &&
    !difficulty.value &&
    !selectedTags.value.length &&
    page.value === 1,
)

const hasActiveFilters = computed(
  () => !!(query.value || category.value || difficulty.value || selectedTags.value.length),
)

function formatDate(iso?: string | null) {
  if (!iso) return ''
  return new Date(iso).toLocaleDateString('en-GB', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  })
}

const DIFF_CLASSES: Record<string, string> = {
  beginner: 'bg-green-50 text-green-700 border-green-200',
  intermediate: 'bg-yellow-50 text-yellow-700 border-yellow-200',
  advanced: 'bg-red-50 text-red-700 border-red-200',
}
</script>

<template>
  <div class="min-h-screen" style="background: var(--background)">
    <!-- ── Search header ──────────────────────────────────────────────────────── -->
    <header class="border-b border-gray-200 bg-white sticky top-0 z-20">
      <div class="max-w-4xl mx-auto px-6 py-4 flex items-center gap-4">
        <RouterLink
          to="/"
          aria-label="Home"
          class="shrink-0 text-gray-500 hover:text-gray-800 transition-colors"
        >
          <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path
              d="M10 19l-7-7m0 0l7-7m-7 7h18"
              stroke-linecap="round"
              stroke-linejoin="round"
              stroke-width="2"
            />
          </svg>
        </RouterLink>
        <form class="flex-1 flex items-center gap-2" @submit.prevent="submitSearch">
          <div class="relative flex-1">
            <AppIcon
              icon="search"
              class="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500 text-[20px]"
            />
            <input
              v-model="inputValue"
              type="text"
              placeholder="Search tutorials…"
              aria-label="Search tutorials"
              autofocus
              class="w-full pl-10 pr-4 py-2.5 rounded-xl border border-gray-200 focus:outline-none focus:border-blue-400 focus:ring-2 focus:ring-blue-100 text-sm placeholder:text-gray-500 transition-all"
            />
          </div>
          <button
            type="submit"
            class="px-5 py-2.5 bg-gray-900 text-white rounded-xl text-sm font-medium hover:bg-gray-700 transition-colors shrink-0"
          >
            Search
          </button>
        </form>
      </div>

      <!-- ── Filter bar ──────────────────────────────────────────────────────── -->
      <div class="max-w-4xl mx-auto px-6 pb-3 flex flex-wrap items-center gap-2">
        <!-- Category pills -->
        <button
          v-for="cat in categories"
          :key="cat"
          class="px-3 py-1 rounded-full text-xs font-medium border transition-colors"
          :class="
            category === cat
              ? 'bg-blue-600 text-white border-blue-600'
              : 'bg-white text-gray-600 border-gray-200 hover:border-gray-300 hover:bg-gray-50'
          "
          @click="setCategory(cat)"
        >
          {{ cat }}
        </button>

        <!-- Difficulty pills -->
        <template v-for="diff in ['beginner', 'intermediate', 'advanced']" :key="diff">
          <button
            class="px-3 py-1 rounded-full text-xs font-medium border transition-colors capitalize"
            :class="
              difficulty === diff
                ? DIFF_CLASSES[diff]
                : 'bg-white text-gray-600 border-gray-200 hover:border-gray-300 hover:bg-gray-50'
            "
            @click="setDifficulty(diff)"
          >
            {{ diff }}
          </button>
        </template>

        <!-- Tag pills -->
        <button
          v-for="tag in allTags.slice(0, 20)"
          :key="tag"
          class="px-2.5 py-1 rounded-full text-xs border transition-colors"
          :class="
            selectedTags.includes(tag)
              ? 'bg-gray-900 text-white border-gray-900'
              : 'bg-white text-gray-500 border-gray-200 hover:border-gray-300 hover:bg-gray-50'
          "
          @click="toggleTag(tag)"
        >
          #{{ tag }}
        </button>

        <!-- Clear all -->
        <button
          v-if="hasActiveFilters"
          class="ml-auto flex items-center gap-1 text-xs text-b-subtle hover:text-gray-800 transition-colors"
          @click="clearAll"
        >
          <AppIcon icon="close" class="text-[14px]" />
          Clear
        </button>
      </div>
    </header>

    <div class="max-w-4xl mx-auto px-6 py-10">
      <h1 class="sr-only">Search tutorials</h1>

      <!-- Active filters summary -->
      <div
        v-if="hasActiveFilters && !loading && !busy && !failed"
        class="mb-6 flex items-center gap-2 flex-wrap"
      >
        <p class="text-sm text-gray-500">
          <template v-if="total > 0">
            <span class="font-semibold text-gray-900"
              >{{ total.toLocaleString() }}{{ totalCapped ? '+' : '' }}</span
            >
            result{{ total === 1 && !totalCapped ? '' : 's' }}
            <template v-if="query">
              for <span class="font-semibold text-gray-900">"{{ query }}"</span></template
            >
          </template>
          <template v-else>No results</template>
        </p>
        <span
          v-if="category"
          class="text-xs px-2 py-0.5 rounded-full bg-blue-50 text-blue-700 border border-blue-100"
          >{{ category }}</span
        >
        <span
          v-if="difficulty"
          class="text-xs px-2 py-0.5 rounded-full capitalize"
          :class="DIFF_CLASSES[difficulty]"
          >{{ difficulty }}</span
        >
        <span
          v-for="tag in selectedTags"
          :key="tag"
          class="text-xs px-2 py-0.5 rounded-full bg-gray-100 text-gray-600"
          >#{{ tag }}</span
        >
      </div>
      <div v-else-if="loading" class="mb-6 h-5 w-48 bg-gray-100 animate-pulse rounded" />

      <!-- Series that match, above the tutorials (PRD SER-4) -->
      <section
        v-if="hasActiveFilters && !loading && !busy && !failed && seriesResults.length"
        class="mb-8"
        aria-labelledby="search-series-heading"
      >
        <h2 id="search-series-heading" class="display text-[20px] font-semibold text-b-ink mb-3">
          Series
        </h2>
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <SeriesCard v-for="s in seriesResults" :key="s.id" :series="s" />
        </div>
        <h2 v-if="results.length" class="display text-[20px] font-semibold text-b-ink mt-8">
          Tutorials
        </h2>
      </section>

      <!-- Empty initial state -->
      <div v-if="!hasActiveFilters && !loading" class="text-center py-24">
        <AppIcon icon="manage_search" class="text-5xl text-gray-200 block mb-4" />
        <p class="text-b-subtle">Enter a search term or pick a filter above</p>
      </div>

      <!-- Loading skeletons -->
      <div v-else-if="loading" class="space-y-4">
        <div v-for="n in 5" :key="n" class="rounded-2xl border border-gray-100 p-6 animate-pulse">
          <div class="h-4 w-24 bg-gray-100 rounded mb-3" />
          <div class="h-5 w-3/4 bg-gray-200 rounded mb-2" />
          <div class="h-4 w-full bg-gray-100 rounded mb-1" />
          <div class="h-4 w-2/3 bg-gray-100 rounded" />
        </div>
      </div>

      <!-- Busy (too many searches at once), or the search failed -->
      <div v-else-if="busy || failed" class="text-center py-24" role="alert">
        <AppIcon
          :icon="busy ? 'hourglass_top' : 'error_outline'"
          class="text-5xl text-gray-200 block mb-4"
        />
        <p class="text-gray-500 font-medium">
          {{ busy ? 'Search is busy' : 'The search didn’t work' }}
        </p>
        <p class="text-gray-500 text-sm mt-1">
          {{ busy ? 'Try again in a moment.' : 'Check your connection, then try again.' }}
        </p>
        <button class="mt-4 text-blue-700 text-sm hover:underline" @click="doSearch">
          Try again
        </button>
      </div>

      <!-- No results -->
      <div
        v-else-if="results.length === 0 && seriesResults.length === 0 && hasActiveFilters"
        class="text-center py-24"
      >
        <AppIcon icon="search_off" class="text-5xl text-gray-200 block mb-4" />
        <p class="text-gray-500 font-medium">
          {{
            totalCapped
              ? 'No more results listed'
              : emptyTrack
                ? `No tutorials in ${category} yet`
                : 'No tutorials found'
          }}
        </p>
        <p class="text-gray-500 text-sm mt-1">
          {{
            totalCapped
              ? 'Only the first 1,000 matches are listed. Add words or filters to narrow the search.'
              : emptyTrack
                ? 'Pick another track above, or search for a topic.'
                : 'Try different keywords or remove some filters.'
          }}
        </p>
        <button class="mt-4 text-blue-700 text-sm hover:underline" @click="clearAll">
          Clear all filters
        </button>
      </div>

      <!-- Results list -->
      <div v-else class="space-y-4">
        <RouterLink
          v-for="r in results"
          :key="r.id"
          :to="`/tutorial/${r.slug}`"
          class="group block rounded-2xl border border-gray-200 bg-white hover:border-gray-300 hover:shadow-md transition-all p-6"
        >
          <!-- Category + difficulty + tags -->
          <div class="flex flex-wrap items-center gap-2 mb-2">
            <span
              v-if="r.category"
              class="text-xs font-medium px-2.5 py-0.5 rounded-full bg-blue-50 text-blue-700"
            >
              {{ r.category }}
            </span>
            <span
              v-if="(r as any).metadata?.difficulty"
              class="text-xs font-medium px-2.5 py-0.5 rounded-full capitalize"
              :class="DIFF_CLASSES[(r as any).metadata.difficulty] ?? 'bg-gray-100 text-gray-600'"
              >{{ (r as any).metadata.difficulty }}</span
            >
            <span
              v-for="tag in (r.tags ?? []).slice(0, 3)"
              :key="tag"
              class="text-xs px-2 py-0.5 rounded bg-gray-100 text-gray-600"
              >#{{ tag }}</span
            >
          </div>

          <h2
            class="text-lg font-semibold text-gray-900 group-hover:text-blue-600 transition-colors mb-1"
          >
            {{ r.title }}
          </h2>
          <p v-if="r.subtitle" class="text-sm text-gray-600 mb-1">{{ r.subtitle }}</p>
          <p class="text-sm text-gray-500 line-clamp-2">{{ r.description }}</p>

          <div class="flex items-center justify-between mt-4 pt-4 border-t border-gray-100">
            <span class="text-xs text-b-subtle">{{ formatDate(r.published_at) }}</span>
            <span
              class="text-xs font-medium text-blue-600 flex items-center gap-1 group-hover:gap-2 transition-all"
            >
              Read
              <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  d="M14 5l7 7m0 0l-7 7m7-7H3"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width="2"
                />
              </svg>
            </span>
          </div>
        </RouterLink>
      </div>

      <!-- Pagination -->
      <div v-if="totalPages > 1" class="flex items-center justify-center gap-2 mt-10">
        <button
          :disabled="page === 1"
          class="px-4 py-2 rounded-xl text-sm border border-gray-200 disabled:opacity-40 hover:bg-gray-50 transition-colors"
          @click="changePage(page - 1)"
        >
          Previous
        </button>
        <span class="text-sm text-gray-500"
          >Page {{ page }} of {{ totalPages }}{{ totalCapped ? '+' : '' }}</span
        >
        <button
          :disabled="page >= totalPages"
          class="px-4 py-2 rounded-xl text-sm border border-gray-200 disabled:opacity-40 hover:bg-gray-50 transition-colors"
          @click="changePage(page + 1)"
        >
          Next
        </button>
      </div>
      <p v-if="totalCapped && totalPages > 1" class="text-center text-xs text-b-subtle mt-3">
        Only the first 1,000 matches are listed. Add words or filters to narrow the search.
      </p>
    </div>
  </div>
</template>

<style scoped>
.line-clamp-2 {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
@keyframes pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
}
.animate-pulse {
  animation: pulse 1.5s ease-in-out infinite;
}
</style>
