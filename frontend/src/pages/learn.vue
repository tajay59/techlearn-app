<template>
  <div class="min-h-screen bg-b-surface font-sans text-b-ink">
    <a href="#results" class="skip-link" @click.prevent="goToResults">Skip to the tutorials</a>

    <SiteNav />

    <!-- ══ WHAT THIS IS, SEARCH AND TRACKS ══════════════════════════════════════ -->
    <section class="bg-b-card border-b border-b-border">
      <div class="max-w-content mx-auto px-4 sm:px-5 md:px-7 pt-6 md:pt-10 pb-5 md:pb-6">
        <div class="flex flex-wrap items-end justify-between gap-x-10 gap-y-4">
          <div>
            <h1 class="display text-[28px] md:text-[36px] font-semibold leading-tight text-b-ink">
              Tutorials
            </h1>
            <p class="text-[14px] leading-[1.55] text-b-muted mt-1">
              Free to read, no account needed.
            </p>
          </div>

          <form role="search" class="flex gap-2 w-full md:w-[380px]" @submit.prevent="submitSearch">
            <input
              v-model="searchText"
              type="search"
              enterkeyhint="search"
              aria-label="Search tutorials"
              placeholder="Search tutorials"
              class="flex-1 min-w-0 h-11 md:h-10 px-3 rounded-brand border border-b-subtle bg-b-card text-[16px] md:text-[14px] text-b-ink placeholder:text-b-muted"
            />
            <button
              type="submit"
              class="shrink-0 h-11 md:h-10 px-4 rounded-brand border border-b-border2 bg-b-card text-[13.5px] font-semibold text-b-ink hover:bg-b-surface transition-colors"
            >
              Search
            </button>
          </form>
        </div>

        <nav aria-label="Tracks" class="mt-5">
          <ul class="flex flex-wrap gap-2">
            <li v-for="f in filters" :key="f.category" class="min-w-0">
              <RouterLink
                :to="listLink(f.category)"
                :aria-current="f.category === category ? 'true' : undefined"
                class="inline-flex max-w-full items-center gap-1.5 min-h-11 md:min-h-8 pl-3.5 md:pl-3 rounded-full border text-[13px] md:text-[12px] font-medium no-underline transition-colors"
                :class="[
                  f.count === null ? 'pr-3.5 md:pr-3' : 'pr-2 md:pr-1.5',
                  f.category === category
                    ? 'bg-brand text-brand-on border-brand'
                    : 'bg-b-card text-b-muted border-b-border hover:border-b-border2 hover:text-b-ink',
                ]"
              >
                <span class="truncate">{{ f.category || 'All' }}</span>
                <span
                  v-if="f.count !== null"
                  class="shrink-0 font-mono text-[11px] leading-none px-1.5 py-1 rounded-full"
                  :class="
                    f.category === category
                      ? 'bg-brand-on/20 text-brand-on'
                      : 'bg-b-surface2 text-b-ink2'
                  "
                >
                  {{ f.count ?? '—'
                  }}<span v-if="f.count" class="sr-only">
                    {{ f.count === 1 ? 'tutorial' : 'tutorials' }}</span
                  >
                </span>
              </RouterLink>
            </li>
            <!-- Hold the tracks' room until they come, so the list doesn't move -->
            <template v-if="!tracksReady">
              <li
                v-for="w in [176, 164, 80, 92, 104]"
                :key="w"
                aria-hidden="true"
                class="h-11 md:h-8 rounded-full bg-b-surface2 loading-card"
                :style="{ width: `${w}px` }"
              />
            </template>
          </ul>
        </nav>
      </div>
    </section>

    <!-- ══ THE LIST ═════════════════════════════════════════════════════════════ -->
    <section class="max-w-content mx-auto px-4 sm:px-5 md:px-7 pt-6 md:pt-8 pb-14">
      <!-- One tutorial an admin chose for the home page's banner -->
      <RouterLink
        v-if="pick && status === 'ready' && !shown.category && shown.page === 1"
        :to="`/tutorial/${pick.slug}`"
        class="group mb-6 md:mb-8 px-4 py-3 rounded-brand border border-b-border bg-b-mauve hover:border-b-border2 transition-colors no-underline text-b-ink flex flex-wrap items-baseline gap-x-4 gap-y-1"
      >
        <span class="text-[13px] text-b-ink2">Featured</span>
        <span
          class="display basis-full md:basis-0 md:grow min-w-0 text-[16px] font-semibold leading-snug group-hover:underline underline-offset-2 decoration-1"
          >{{ pick.title }}</span
        >
        <span class="font-mono text-[11px] text-b-ink2">{{ pickFacts }}</span>
      </RouterLink>

      <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 mb-4">
        <h2
          id="results"
          ref="resultsHeading"
          tabindex="-1"
          class="results-heading display text-[22px] font-semibold leading-snug text-b-ink min-w-0 [overflow-wrap:anywhere]"
        >
          <!-- Moving focus here cuts off the status, so the heading says the page itself -->
          <span :aria-hidden="pageNote ? 'true' : undefined">{{ heading }}</span>
          <span v-if="pageNote" class="sr-only">{{ heading }}, {{ pageNote }}</span>
        </h2>
        <p
          v-if="status === 'ready' && shown.total"
          class="text-[13px] text-b-muted"
          aria-hidden="true"
        >
          Newest first <span class="font-mono text-[11px] ml-2">{{ rangeLabel }}</span>
        </p>
      </div>
      <p class="sr-only" role="status">{{ announcement }}</p>

      <!-- Couldn't be loaded -->
      <div
        v-if="status === 'failed'"
        role="alert"
        class="bg-b-card border border-b-border rounded-brand px-5 py-8"
      >
        <p class="text-[14px] font-semibold text-b-ink">The tutorials couldn’t be loaded</p>
        <p class="text-[14px] text-b-muted mt-1">{{ failure }}</p>
        <button
          class="mt-5 min-h-11 md:min-h-10 px-[18px] rounded-brand bg-b-card text-b-ink text-[13.5px] font-semibold border border-b-border2 hover:bg-b-surface transition-colors"
          @click="retry"
        >
          Try again
        </button>
      </div>

      <!-- Loading: cards of the real size, so nothing below jumps far -->
      <div v-else-if="status === 'loading'" :class="GRID" aria-hidden="true">
        <div
          v-for="n in 8"
          :key="n"
          class="bg-b-card border border-b-border rounded-brand p-4 h-[190px] flex flex-col gap-2.5 loading-card"
        >
          <div class="h-4 bg-b-surface2 rounded w-4/5" />
          <div class="h-3 bg-b-surface2 rounded" />
          <div class="h-3 bg-b-surface2 rounded w-2/3" />
          <div class="h-3 bg-b-surface2 rounded w-1/2 mt-auto" />
        </div>
      </div>

      <!-- Nothing to list -->
      <div
        v-else-if="!shown.items.length"
        class="bg-b-card border border-b-border rounded-brand px-5 py-8"
      >
        <template v-if="shown.category">
          <p class="text-[14px] text-b-muted">
            No tutorials here yet. Pick another track, or see them all.
          </p>
          <RouterLink
            :to="listLink('')"
            :aria-current="undefined"
            class="mt-5 inline-flex items-center min-h-11 md:min-h-10 px-[18px] rounded-brand bg-b-card text-b-ink text-[13.5px] font-semibold border border-b-border2 no-underline hover:bg-b-surface transition-colors"
          >
            Show all tutorials
          </RouterLink>
        </template>
        <p v-else class="text-[14px] text-b-muted">
          No tutorials yet. They appear here once they are published.
        </p>
      </div>

      <div v-else :class="GRID">
        <TutorialCard v-for="t in shown.items" :key="t.id" :tutorial="t" show-date />
      </div>

      <!-- Pages. RouterLink calls every link to /learn the current page, whatever
           its query, so each one here sets aria-current itself. -->
      <nav v-if="status === 'ready' && totalPages > 1" aria-label="Pages" class="mt-8">
        <ul class="flex flex-wrap items-center gap-1.5">
          <li>
            <RouterLink
              v-if="shown.page > 1"
              :to="listLink(shown.category, shown.page - 1)"
              rel="prev"
              :aria-current="undefined"
              class="page-link px-3"
              >Previous</RouterLink
            >
            <span v-else class="page-link page-link--off px-3" aria-hidden="true">Previous</span>
          </li>
          <li v-for="(p, i) in pageWindow" :key="i">
            <span
              v-if="p === '…'"
              class="inline-block w-6 text-center text-[13px] text-b-muted"
              aria-hidden="true"
              >…</span
            >
            <RouterLink
              v-else
              :to="listLink(shown.category, p)"
              class="page-link"
              :class="{ 'page-link--current': p === shown.page }"
              :aria-label="`Page ${p}`"
              :aria-current="p === shown.page ? 'page' : undefined"
              >{{ p }}</RouterLink
            >
          </li>
          <li>
            <RouterLink
              v-if="shown.page < totalPages"
              :to="listLink(shown.category, shown.page + 1)"
              rel="next"
              :aria-current="undefined"
              class="page-link px-3"
              >Next</RouterLink
            >
            <span v-else class="page-link page-link--off px-3" aria-hidden="true">Next</span>
          </li>
        </ul>
      </nav>
    </section>

    <SiteFooter />
  </div>
</template>

<script setup lang="ts">
// The tutorial catalogue. The address holds the track and the page
// (/learn?category=IoT&page=2), so a list can be shared, reloaded and gone
// back to; everything shown follows from it.
import { ref, computed, watch, nextTick, onMounted, onUnmounted } from 'vue'
import {
  RouterLink,
  onBeforeRouteLeave,
  onBeforeRouteUpdate,
  useRoute,
  useRouter,
} from 'vue-router'
import api from '@/composables/useApi'
import type { Track, Tutorial } from '@/types/tutorial'
import SiteNav from '@/components/SiteNav.vue'
import SiteFooter from '@/components/SiteFooter.vue'
import TutorialCard from '@/components/TutorialCard.vue'
import { slideTutorialSlug } from '@/utils/bannerTargets'
import { setPageMeta } from '@/utils/pageMeta'

interface PublishedPage {
  data: Tutorial[]
  meta: { total: number }
}

const PER_PAGE = 12
const GRID = 'grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3'

const route = useRoute()
const router = useRouter()

// ── What the address asks for ──────────────────────────────────────────────────

const category = computed(() =>
  typeof route.query.category === 'string' ? route.query.category : '',
)
const page = computed(() => {
  const n = Number(route.query.page)
  return Number.isInteger(n) && n > 0 && n < 10_000 ? n : 1
})

// "/learn/" is this page too, so the name is compared, not the path
const onThisPage = () => route.name === '/learn'

function listLink(cat: string, n = 1) {
  return {
    path: '/learn',
    query: { ...(cat && { category: cat }), ...(n > 1 && { page: String(n) }) },
  }
}

// ── The list ───────────────────────────────────────────────────────────────────

// The last answer, kept with the track and page it is for: a heading or a
// count never describes cards from another request.
const shown = ref({ category: '', page: 1, total: 0, items: [] as Tutorial[] })
const status = ref<'loading' | 'ready' | 'failed'>('loading')
const failure = ref('')
let latest = 0
let slowTimer: number | undefined

/** `alongside` is waited for too, when it shows above the cards. */
async function load(alongside?: Promise<unknown>): Promise<void> {
  const request = ++latest
  const asked = { category: category.value, page: page.value }
  // A quick answer replaces the cards directly; placeholders only for a slow one
  clearTimeout(slowTimer)
  slowTimer = window.setTimeout(() => {
    status.value = 'loading'
  }, 250)
  try {
    const { data } = await api.get<PublishedPage>('/tutorials/published', {
      params: {
        page: asked.page,
        per_page: PER_PAGE,
        ...(asked.category && { category: asked.category }),
      },
    })
    await alongside
    if (request !== latest) return // the reader has moved on
    const lastPage = Math.max(1, Math.ceil(data.meta.total / PER_PAGE))
    // An old link to a page that is gone. With no tutorials at all the track may
    // only be misspelt: loadTracks corrects it, and the page still counts.
    if (data.meta.total && asked.page > lastPage) {
      await router.replace(listLink(asked.category, lastPage))
      return
    }
    shown.value = { ...asked, total: data.meta.total, items: data.data }
    status.value = 'ready'
  } catch (e) {
    if (request !== latest) return
    const answered = !!(e as { response?: unknown }).response
    failure.value = answered
      ? 'Something went wrong on our side. Try again in a moment.'
      : 'Check your connection, then try again.'
    status.value = 'failed'
  } finally {
    if (request === latest) clearTimeout(slowTimer)
  }
}

async function retry() {
  status.value = 'loading'
  resultsHeading.value?.focus() // the button is about to go
  loadTracks()
  await load()
}

const totalPages = computed(() => Math.ceil(shown.value.total / PER_PAGE))

const pageWindow = computed<(number | '…')[]>(() => {
  const last = totalPages.value
  const cur = shown.value.page
  if (last <= 7) return Array.from({ length: last }, (_, i) => i + 1)
  const near = [cur - 1, cur, cur + 1].filter(p => p > 1 && p < last)
  return [
    1,
    ...(near[0] > 2 ? ['…' as const] : []),
    ...near,
    ...(near[near.length - 1] < last - 1 ? ['…' as const] : []),
    last,
  ]
})

const pageNote = computed(() =>
  status.value === 'ready' && totalPages.value > 1
    ? `page ${shown.value.page} of ${totalPages.value}`
    : '',
)

const heading = computed(
  () => (status.value === 'ready' ? shown.value.category : category.value) || 'All tutorials',
)

const rangeLabel = computed(() => {
  const { page: n, total, items } = shown.value
  const first = (n - 1) * PER_PAGE + 1
  return totalPages.value > 1
    ? `${first}–${first + items.length - 1} of ${total}`
    : `${total} ${total === 1 ? 'tutorial' : 'tutorials'}`
})

// For screen readers; the failure has its own alert
const announcement = computed(() => {
  if (status.value === 'loading') return 'Loading tutorials'
  if (status.value === 'failed') return ''
  return shown.value.total
    ? `${heading.value}: ${rangeLabel.value}, newest first`
    : `${heading.value}: no tutorials`
})

// ── Tracks ─────────────────────────────────────────────────────────────────────

const tracks = ref<{ category: string; count: number }[]>([])
const libraryTotal = ref<number | null>(null)
const tracksReady = ref(false)

// A count is undefined while it loads, and null when there is none to show
interface Filter {
  category: string
  count: number | null | undefined
}
const filters = computed<Filter[]>(() => {
  const list: Filter[] = [
    { category: '', count: tracksReady.value ? libraryTotal.value : undefined },
    ...tracks.value,
  ]
  // The chosen track stays visible even if it is empty or the list failed
  if (!list.some(f => f.category === category.value))
    list.push({ category: category.value, count: null })
  return list
})

async function loadTracks() {
  const [list, stats] = await Promise.allSettled([
    api.get<Track[]>('/tracks'),
    api.get<{ tutorial_count: number }>('/tutorials/public/stats'),
  ])
  if (list.status === 'fulfilled')
    tracks.value = list.value.data
      .filter(t => t.tutorial_count > 0)
      .map(t => ({ category: t.name, count: t.tutorial_count }))
      .sort((a, b) => a.category.localeCompare(b.category))
  if (stats.status === 'fulfilled') libraryTotal.value = stats.value.data.tutorial_count
  tracksReady.value = true
  // A link typed by hand may spell the track in other capitals; the filter is exact
  const asked = category.value
  if (!onThisPage() || tracks.value.some(t => t.category === asked)) return
  const track = tracks.value.find(t => t.category.toLowerCase() === asked.toLowerCase())
  if (track) router.replace(listLink(track.category, page.value))
}

// ── The featured tutorial ──────────────────────────────────────────────────────

const pick = ref<Tutorial | null>(null)
const pickFacts = computed(() =>
  [
    pick.value?.category,
    pick.value?.metadata?.read_time_minutes && `${pick.value.metadata.read_time_minutes} min`,
    pick.value?.metadata?.difficulty,
  ]
    .filter(Boolean)
    .join(' · '),
)

// The first of the home banner's tutorial slides that is published
async function findPick(): Promise<Tutorial | null> {
  try {
    const { data: slides } =
      await api.get<{ kind: string; href?: string | null; tag?: string | null }[]>(
        '/settings/banners',
      )
    const slugs = slides
      .filter(s => s.kind === 'tutorial')
      .map(slideTutorialSlug)
      .filter(s => s !== null)
    if (!slugs.length) return null
    const { data: published } = await api.get<PublishedPage>('/tutorials/published', {
      params: { per_page: 100 },
    })
    for (const slug of slugs) {
      const found = published.data.find(t => t.slug === slug)
      if (found) return found
      if (published.meta.total <= published.data.length) continue // not published
      try {
        return (await api.get<Tutorial>(`/tutorials/by-slug/${slug}`)).data
      } catch {
        /* not published: the next slide */
      }
    }
  } catch {
    /* the page works without it */
  }
  return null
}

// ── Search ─────────────────────────────────────────────────────────────────────

const searchText = ref('')

function submitSearch() {
  const q = searchText.value.trim()
  if (q) router.push({ path: '/search', query: { q } })
}

// ── Moving around ──────────────────────────────────────────────────────────────

const resultsHeading = ref<HTMLElement | null>(null)

function goToResults() {
  resultsHeading.value?.scrollIntoView()
  resultsHeading.value?.focus({ preventScroll: true })
}

// Where the reader was in each history entry. The browser can't put them back
// by itself: the cards aren't there yet when it tries.
interface Place {
  path: string
  top: number
  href: string | null
  unloaded: boolean
}
interface EntryState {
  position?: number
  forward?: string | null
}
const entryState = () => (window.history.state ?? {}) as EntryState
const placeKey = (position: number | undefined) => `learn-place:${position}`

let entry = entryState().position
let top = 0
const trackTop = () => {
  top = window.scrollY
}

function savePlace(path: string, unloaded = false) {
  // Leaving by a link, the page is still where the reader left it. After Back
  // the browser may have moved it already, so the last scroll seen counts.
  if (entryState().position === entry) trackTop()
  const href = document.activeElement?.getAttribute('href') ?? null
  const place: Place = { path, top, href, unloaded }
  try {
    sessionStorage.setItem(placeKey(entry), JSON.stringify(place))
  } catch {
    /* storage is off or full */
  }
}

/** The place to go back to, or null on a new visit. */
function takePlace(): Place | null {
  const { position, forward } = entryState()
  entry = position
  try {
    const place = JSON.parse(sessionStorage.getItem(placeKey(position)) ?? 'null') as Place | null
    sessionStorage.removeItem(placeKey(position))
    // An entry gone back to has one after it; a reloaded one was unloaded. A new
    // entry may reuse the number of an old one, and has neither.
    return place && place.path === route.fullPath && (forward || place.unloaded) ? place : null
  } catch {
    return null
  }
}

// Once the reader scrolls, types or clicks, the page no longer moves by itself
let busy = false
const READER_EVENTS = ['pointerdown', 'wheel', 'touchstart', 'keydown'] as const
const onReader = () => {
  busy = true
}

async function returnTo(place: Place) {
  await nextTick()
  if (busy) return
  window.scrollTo(0, place.top)
  if (!place.href) return
  const link = [...document.querySelectorAll<HTMLElement>('main a[href]')].find(
    a => a.getAttribute('href') === place.href,
  )
  link?.focus({ preventScroll: true })
}

onBeforeRouteUpdate((_to, from) => {
  savePlace(from.fullPath)
})
onBeforeRouteLeave((_to, from) => {
  savePlace(from.fullPath)
})
const onPageHide = () => savePlace(route.fullPath, true)

function describePage() {
  setPageMeta(
    category.value ? `${category.value} tutorials · techlearn` : 'Tutorials · techlearn',
    `Free, hands-on ${category.value ? `${category.value} ` : ''}tutorials on TechLearn, to read without an account.`,
  )
}

let listed = '' // the track and page last asked for

watch(
  () => route.fullPath,
  async () => {
    if (!onThisPage()) return // leaving the page
    const [oldCategory, oldPage] = JSON.parse(listed) as [string, number]
    listed = JSON.stringify([category.value, page.value])
    const sameTrack = category.value === oldCategory
    const place = takePlace()
    const path = route.fullPath
    busy = false
    describePage()

    const paging = !place && sameTrack && page.value !== oldPage
    if (paging) goToResults()
    else if (!place && (resultsHeading.value?.getBoundingClientRect().top ?? 0) < 0)
      window.scrollTo(0, 0)
    if (sameTrack && page.value === oldPage) {
      // only the address is spelt another way
      if (place) await returnTo(place)
      return
    }

    const hadFocus = document.activeElement !== document.body
    await load()
    if (path !== route.fullPath) return
    if (place) return returnTo(place)
    await nextTick()
    if (busy) return
    if (paging) resultsHeading.value?.scrollIntoView() // the featured line may be back above it
    // The link that was used may have gone with the old list
    if (hadFocus && document.activeElement === document.body)
      resultsHeading.value?.focus({ preventScroll: true })
  },
)

onMounted(async () => {
  window.addEventListener('scroll', trackTop, { passive: true })
  window.addEventListener('pagehide', onPageHide)
  READER_EVENTS.forEach(e => window.addEventListener(e, onReader, { passive: true, capture: true }))
  listed = JSON.stringify([category.value, page.value])
  describePage()
  const place = takePlace()
  if (!place) window.scrollTo(0, 0)
  loadTracks()
  // The featured line sits above the cards: it comes with them, or not at all
  const late = new Promise<null>(resolve => setTimeout(() => resolve(null), 1000))
  const picked = Promise.race([findPick(), late]).then(p => {
    pick.value = p
  })
  await load(category.value || page.value > 1 ? undefined : picked)
  if (place && place.path === route.fullPath) await returnTo(place)
})

onUnmounted(() => {
  latest++
  clearTimeout(slowTimer)
  window.removeEventListener('scroll', trackTop)
  window.removeEventListener('pagehide', onPageHide)
  READER_EVENTS.forEach(e => window.removeEventListener(e, onReader, { capture: true }))
})
</script>

<style scoped>
.skip-link {
  position: fixed;
  top: 8px;
  left: 8px;
  z-index: 50;
  padding: 10px 16px;
  border-radius: var(--brand-radius);
  background: var(--brand-primary);
  color: var(--brand-on);
  font-size: 14px;
  font-weight: 600;
}
.skip-link:not(:focus) {
  transform: translateY(-200%);
}

/* Clear of the header, which stays at the top (56px, 48px from 960px) */
.results-heading {
  scroll-margin-top: 76px;
}
.results-heading:focus {
  outline: none;
}
.results-heading:focus-visible {
  outline: 2px solid var(--brand-primary);
  outline-offset: 4px;
  border-radius: 2px;
}

.page-link {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 44px;
  min-height: 44px;
  border: 1px solid var(--b-border);
  border-radius: var(--brand-radius);
  background: var(--b-card);
  color: var(--b-ink-2);
  font-size: 13px;
  font-weight: 500;
  font-variant-numeric: tabular-nums;
  text-decoration: none;
  transition: border-color 0.15s;
}
.page-link:hover {
  border-color: var(--b-border-2);
}
.page-link--current {
  background: var(--brand-primary);
  border-color: var(--brand-primary);
  color: var(--brand-on);
}
.page-link--off,
.page-link--off:hover {
  color: var(--b-subtle);
  background: transparent;
  border-color: transparent;
}
@media (min-width: 960px) {
  .page-link {
    min-width: 36px;
    min-height: 36px;
  }
}

.loading-card {
  animation: loading 1.5s ease-in-out infinite;
}
@keyframes loading {
  50% {
    opacity: 0.55;
  }
}
@media (prefers-reduced-motion: reduce) {
  .loading-card {
    animation: none;
  }
}
</style>
