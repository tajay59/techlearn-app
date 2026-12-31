<script setup lang="ts">
import { ref, watch, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '@/composables/useApi'
import type { Tutorial } from '@/types/tutorial'
import { setPageMeta } from '@/utils/pageMeta'
import SiteLogo from '@/components/SiteLogo.vue'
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
</script>

<template>
  <div class="min-h-screen bg-b-surface font-sans text-b-ink">
    <!-- ── The search and its filters ───────────────────────────────────────── -->
    <header class="border-b border-b-border bg-b-card md:sticky md:top-0 md:z-20">
      <div
        class="mx-auto flex max-w-4xl items-center gap-3 px-4 pt-4 pb-3 sm:gap-4 sm:px-5 md:px-7"
      >
        <RouterLink
          to="/"
          aria-label="Home"
          class="grid size-10 shrink-0 place-items-center rounded-brand no-underline max-sm:-ml-2"
        >
          <SiteLogo :size="26" :word="false" />
        </RouterLink>
        <form class="flex flex-1 items-center gap-2" @submit.prevent="submitSearch">
          <div class="relative min-w-0 flex-1">
            <AppIcon
              icon="search"
              size="18"
              class="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-b-muted"
            />
            <input
              v-model="inputValue"
              type="text"
              enterkeyhint="search"
              placeholder="Search tutorials…"
              aria-label="Search tutorials"
              autofocus
              class="field h-11 pl-9 text-[16px] md:h-10 md:text-[14px]"
            />
          </div>
          <button type="submit" class="btn btn-primary h-11 md:h-10">Search</button>
        </form>
      </div>

      <!-- On a phone the filters are one row that scrolls, so the results stay in sight -->
      <div class="mx-auto max-w-4xl">
        <div
          class="filters flex items-center gap-2 px-4 pb-3 max-md:overflow-x-auto sm:px-5 md:flex-wrap md:px-7"
        >
          <button
            v-for="cat in categories"
            :key="cat"
            type="button"
            class="filter"
            :class="{ 'filter--on': category === cat }"
            :aria-pressed="category === cat"
            @click="setCategory(cat)"
          >
            {{ cat }}
          </button>
          <button
            v-for="diff in ['beginner', 'intermediate', 'advanced']"
            :key="diff"
            type="button"
            class="filter"
            :class="{ 'filter--on': difficulty === diff }"
            :aria-pressed="difficulty === diff"
            @click="setDifficulty(diff)"
          >
            {{ diff }}
          </button>
          <button
            v-for="tag in allTags.slice(0, 20)"
            :key="tag"
            type="button"
            class="filter font-mono"
            :class="{ 'filter--on': selectedTags.includes(tag) }"
            :aria-pressed="selectedTags.includes(tag)"
            @click="toggleTag(tag)"
          >
            #{{ tag }}
          </button>
          <button
            v-if="hasActiveFilters"
            type="button"
            class="btn btn-sm btn-quiet shrink-0 md:ml-auto"
            @click="clearAll"
          >
            <AppIcon icon="close" size="14" />Clear
          </button>
        </div>
      </div>
    </header>

    <div class="mx-auto max-w-4xl px-4 pt-6 pb-16 sm:px-5 md:px-7 md:pt-8">
      <h1 class="sr-only">Search tutorials</h1>

      <!-- What was asked, and how much there is -->
      <p
        v-if="hasActiveFilters && !loading && !busy && !failed"
        class="mb-4 flex flex-wrap items-baseline gap-x-2 text-[14px] text-b-muted"
      >
        <template v-if="total > 0">
          <span>
            <span class="font-semibold text-b-ink"
              >{{ total.toLocaleString() }}{{ totalCapped ? '+' : '' }}</span
            >
            result{{ total === 1 && !totalCapped ? '' : 's' }}
            <template v-if="query">
              for <span class="font-semibold text-b-ink">"{{ query }}"</span></template
            >
          </span>
        </template>
        <template v-else>No results</template>
        <span v-if="category || difficulty || selectedTags.length" class="font-mono text-[12px]">{{
          [category, difficulty, ...selectedTags.map(t => `#${t}`)].filter(Boolean).join(' · ')
        }}</span>
      </p>
      <div v-else-if="loading" class="skeleton mb-4 h-5 w-48 animate-pulse" aria-hidden="true" />

      <!-- Series that match, above the tutorials (PRD SER-4) -->
      <section
        v-if="hasActiveFilters && !loading && !busy && !failed && seriesResults.length"
        class="mb-8"
        aria-labelledby="search-series-heading"
      >
        <h2 id="search-series-heading" class="display mb-3 text-[20px] font-semibold">Series</h2>
        <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <SeriesCard v-for="s in seriesResults" :key="s.id" :series="s" />
        </div>
        <h2 v-if="results.length" class="display mt-8 text-[20px] font-semibold">Tutorials</h2>
      </section>

      <!-- Nothing asked yet -->
      <p v-if="!hasActiveFilters && !loading" class="text-[14px] text-b-muted">
        Enter a search term or pick a filter above
      </p>

      <div
        v-else-if="loading"
        class="divide-y divide-b-border rounded-brand border border-b-border bg-b-card"
        aria-hidden="true"
      >
        <div v-for="n in 5" :key="n" class="px-4 py-5 sm:px-5">
          <div class="skeleton h-5 w-3/5 animate-pulse" />
          <div class="skeleton mt-3 h-4 w-full animate-pulse" />
          <div class="skeleton mt-3 h-3 w-2/5 animate-pulse" />
        </div>
      </div>

      <!-- Busy (too many searches at once), or the search failed -->
      <div
        v-else-if="busy || failed"
        class="rounded-brand border border-b-border bg-b-card px-5 py-8"
        role="alert"
      >
        <p class="text-[14px] font-semibold">
          {{ busy ? 'Search is busy' : 'The search didn’t work' }}
        </p>
        <p class="mt-1 text-[14px] text-b-muted">
          {{ busy ? 'Try again in a moment.' : 'Check your connection, then try again.' }}
        </p>
        <button type="button" class="btn mt-5" @click="doSearch">Try again</button>
      </div>

      <!-- No results -->
      <div
        v-else-if="results.length === 0 && seriesResults.length === 0 && hasActiveFilters"
        class="rounded-brand border border-b-border bg-b-card px-5 py-8"
      >
        <p class="text-[14px] font-semibold">
          {{
            totalCapped
              ? 'No more results listed'
              : emptyTrack
                ? `No tutorials in ${category} yet`
                : 'No tutorials found'
          }}
        </p>
        <p class="mt-1 text-[14px] text-b-muted">
          {{
            totalCapped
              ? 'Only the first 1,000 matches are listed. Add words or filters to narrow the search.'
              : emptyTrack
                ? 'Pick another track above, or search for a topic.'
                : 'Try different keywords or remove some filters.'
          }}
        </p>
        <button type="button" class="btn mt-5" @click="clearAll">Clear all filters</button>
      </div>

      <!-- Results -->
      <div
        v-else
        class="divide-y divide-b-border overflow-hidden rounded-brand border border-b-border bg-b-card"
      >
        <RouterLink
          v-for="r in results"
          :key="r.id"
          :to="`/tutorial/${r.slug}`"
          class="result group block px-4 py-4 text-b-ink no-underline transition-colors hover:bg-b-surface sm:px-5"
        >
          <h2
            class="display text-[17px] font-semibold leading-snug decoration-1 underline-offset-2 group-hover:underline"
          >
            {{ r.title }}
          </h2>
          <p v-if="r.subtitle" class="mt-0.5 text-[14px] text-b-ink2">{{ r.subtitle }}</p>
          <p class="mt-1 line-clamp-2 max-w-[72ch] text-[14px] leading-[1.55] text-b-muted">
            {{ r.description }}
          </p>
          <p class="mt-2.5 flex flex-wrap gap-x-3 gap-y-1 font-mono text-[12px] text-b-muted">
            <span v-if="r.category" class="text-b-ink2">{{ r.category }}</span>
            <span v-if="r.metadata?.difficulty">{{ r.metadata.difficulty }}</span>
            <span v-if="r.published_at">{{ formatDate(r.published_at) }}</span>
            <span v-for="tag in (r.tags ?? []).slice(0, 3)" :key="tag">#{{ tag }}</span>
          </p>
        </RouterLink>
      </div>

      <nav
        v-if="totalPages > 1"
        aria-label="Pages"
        class="mt-6 flex items-center justify-center gap-3"
      >
        <button type="button" class="btn" :disabled="page === 1" @click="changePage(page - 1)">
          Previous
        </button>
        <span class="text-[13px] tabular-nums text-b-muted"
          >Page {{ page }} of {{ totalPages }}{{ totalCapped ? '+' : '' }}</span
        >
        <button
          type="button"
          class="btn"
          :disabled="page >= totalPages"
          @click="changePage(page + 1)"
        >
          Next
        </button>
      </nav>
      <p v-if="totalCapped && totalPages > 1" class="mt-3 text-center text-[13px] text-b-muted">
        Only the first 1,000 matches are listed. Add words or filters to narrow the search.
      </p>
    </div>
  </div>
</template>

<style scoped>
/* The tracks on the Learn page look the same */
.filter {
  flex-shrink: 0;
  min-height: 32px;
  padding: 0 12px;
  border: 1px solid var(--b-border);
  border-radius: 9999px;
  background: var(--b-card);
  color: var(--b-muted);
  font-size: 12.5px;
  font-weight: 500;
  white-space: nowrap;
  transition:
    border-color 120ms ease-out,
    color 120ms ease-out;
}
.filter:hover {
  border-color: var(--b-border-2);
  color: var(--b-ink);
}
.filter--on,
.filter--on:hover {
  border-color: var(--brand-primary);
  background: var(--brand-primary);
  color: var(--brand-on);
}
.filters {
  scrollbar-width: none;
}
/* Inside the list, which cuts off what sticks out */
.result:focus-visible {
  outline-offset: -2px;
}
@media (pointer: coarse) {
  .filter {
    min-height: 40px;
  }
}
</style>
