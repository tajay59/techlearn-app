<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import api from '@/composables/useApi'
import { objectId } from '@/utils/seriesUrl'
import { loadFontsIn } from '@/utils/tutorialFonts'
import { setPageMeta } from '@/utils/pageMeta'
import type { Tutorial, Block, PageTree } from '@/types/tutorial'
import ViewerBlock from '@/components/viewer/ViewerBlock.vue'
import PageNotFound from '@/components/PageNotFound.vue'
import SeriesBar from '@/components/series/SeriesBar.vue'
import { finishedTutorials } from '@/utils/seriesProgress'
import type { PublicSeries } from '@/types/series'

const route = useRoute('/tutorial/[slug]')
const auth = useAuthStore()

const tutorial = ref<Tutorial | null>(null)
const pageTree = ref<PageTree | null>(null)
const loading = ref(true)
const notFound = ref(false)
const readPct = ref(0)
const resumedAt = ref(0) // where an earlier visit stopped; 0 on a first visit
const lastBlockId = ref<string | null>(null)

// The series this tutorial is part of, if any (PRD SER-2, SER-3)
const series = ref<PublicSeries | null>(null)
const seriesDone = ref<Set<string>>(new Set())

async function loadSeries(tutorialId: string) {
  const tid = objectId(tutorialId)
  if (!tid) return
  try {
    series.value = (await api.get<PublicSeries>(`/series/for-tutorial/${tid}`)).data
    seriesDone.value = await finishedTutorials(auth.isAuthenticated)
  } catch {
    /* 404: not in a published series; anything else: no bar */
  }
}

// Local toast (no PrimeVue dependency)
const toast = ref<{ msg: string; type: 'ok' | 'err' } | null>(null)
function showToast(msg: string, type: 'ok' | 'err' = 'err') {
  toast.value = { msg, type }
  setTimeout(() => {
    toast.value = null
  }, 3500)
}

// Blocks sorted by display_order, visible only
const blocks = computed<Block[]>(() =>
  (pageTree.value?.layout ?? [])
    .filter(b => b.visible)
    .sort((a, b) => a.display_order - b.display_order),
)

// ── Time-on-page tracking ─────────────────────────────────────────────────────
let _startTime = 0
let _timeSpent = 0 // seconds accumulated in previous saves; reset after each save

// ── Fetch ────────────────────────────────────────────────────────────────────
onMounted(async () => {
  _startTime = Date.now()
  const slug = route.params.slug as string
  let fetchOk = false
  try {
    const [tutRes, treeRes] = await Promise.all([
      api.get<Tutorial>(`/tutorials/by-slug/${slug}`),
      api.get<PageTree>(`/tutorials/by-slug/${slug}/page-tree`),
    ])
    tutorial.value = tutRes.data
    pageTree.value = treeRes.data
    fetchOk = true
  } catch (err: any) {
    if (err.response?.status === 404) notFound.value = true
    else showToast('Could not load tutorial')
  } finally {
    loading.value = false
  }

  if (!fetchOk) return

  loadFontsIn(tutorial.value, pageTree.value)
  const t = tutorial.value
  setPageMeta(t ? `${t.title} · techlearn` : 'Tutorial · techlearn', t?.description || undefined)

  if (t) void loadSeries(t.id)
  await loadProgress()
  await nextTick()
  setupProgressTracking()
  schedulePeriodicSave()
})

onBeforeUnmount(() => {
  observer?.disconnect()
  clearInterval(_saveInterval)
  saveProgress()
})

// ── Progress — load ──────────────────────────────────────────────────────────
const STORAGE_KEY = 'techlearn_progress'

function progressKey() {
  return tutorial.value?.id ?? ''
}

async function loadProgress() {
  const key = progressKey()
  if (!key) return

  // localStorage for everyone (anonymous and authed)
  try {
    const stored = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '{}')
    if (stored[key]) {
      readPct.value = stored[key].read_percentage ?? 0
      lastBlockId.value = stored[key].last_block_id ?? null
      _timeSpent = stored[key].time_spent_seconds ?? 0
    }
  } catch {
    /* ignore */
  }

  // Authenticated: prefer DB values (more accurate cross-device)
  if (auth.isAuthenticated) {
    try {
      const res = await api.get(`/progress/${key}`)
      const d = res.data
      if (d.read_percentage > readPct.value) readPct.value = d.read_percentage
      if (d.last_block_id) lastBlockId.value = d.last_block_id
      if (d.time_spent_seconds) _timeSpent = d.time_spent_seconds
    } catch {
      /* 404 = no record yet, that's fine */
    }
  }

  resumedAt.value = readPct.value

  // Scroll to last position after DOM renders
  if (lastBlockId.value) {
    await nextTick()
    const el = document.querySelector(`[data-block-id="${lastBlockId.value}"]`)
    if (el) {
      await loadImagesAbove(el)
      // Don't pull back a reader who has already started to scroll.
      if (window.scrollY < 50) el.scrollIntoView({ behavior: 'smooth', block: 'center' })
    }
  }
}

// Lazy images have no height until they load, so ones above the target would
// push it down after the scroll. Load them first, for at most 3 seconds.
async function loadImagesAbove(el: Element) {
  const above = [...document.querySelectorAll<HTMLImageElement>('.tutorial-canvas img')].filter(
    img => !img.complete && img.compareDocumentPosition(el) & Node.DOCUMENT_POSITION_FOLLOWING,
  )
  if (!above.length) return
  const loaded = above.map(
    img =>
      new Promise<void>(resolve => {
        img.addEventListener('load', () => resolve(), { once: true })
        img.addEventListener('error', () => resolve(), { once: true })
        img.loading = 'eager'
      }),
  )
  await Promise.race([Promise.all(loaded), new Promise(resolve => setTimeout(resolve, 3000))])
}

// ── Progress — save ──────────────────────────────────────────────────────────
function currentTimeSpent(): number {
  return _timeSpent + Math.floor((Date.now() - _startTime) / 1000)
}

function saveProgress() {
  const key = progressKey()
  if (!key) return

  const timeSpent = currentTimeSpent()
  const payload = {
    read_percentage: readPct.value,
    last_block_id: lastBlockId.value,
    time_spent_seconds: timeSpent,
    last_accessed: new Date().toISOString(),
  }

  // Always write localStorage
  try {
    const stored = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '{}')
    stored[key] = payload
    localStorage.setItem(STORAGE_KEY, JSON.stringify(stored))
  } catch {
    /* ignore */
  }

  // Authenticated: also persist to API (fire-and-forget)
  if (auth.isAuthenticated) {
    api.put(`/progress/${key}`, payload).catch(() => {})
  }

  // Reset accumulator so next save doesn't double-count elapsed time
  _timeSpent = timeSpent
  _startTime = Date.now()
}

// Periodic save every 15 seconds while reading
let _saveInterval: ReturnType<typeof setInterval>
function schedulePeriodicSave() {
  _saveInterval = setInterval(saveProgress, 15_000)
}

// ── Progress — IntersectionObserver ──────────────────────────────────────────
let observer: IntersectionObserver | null = null

function setupProgressTracking() {
  observer = new IntersectionObserver(
    entries => {
      let changed = false
      entries.forEach(entry => {
        if (!entry.isIntersecting) return
        const el = entry.target as HTMLElement
        const order = Number(el.dataset.order ?? 0)
        const total = blocks.value.length || 1
        const pct = Math.round(((order + 1) / total) * 100)
        const bid = el.dataset.blockId ?? null

        if (pct > readPct.value) {
          readPct.value = pct
          changed = true
        }
        if (bid) {
          lastBlockId.value = bid
          changed = true
        }
      })
      if (changed) saveProgress()
    },
    { threshold: 0.4 },
  )

  document.querySelectorAll('[data-block-id]').forEach(el => observer!.observe(el))
}

// ── Helpers ──────────────────────────────────────────────────────────────────
function formatDate(iso?: string | null) {
  if (!iso) return ''
  return new Date(iso).toLocaleDateString('en-GB', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  })
}

// Grid column span → Tailwind class (must be static strings for purge-safety)
const COL_SPAN: Record<number, string> = {
  1: 'col-span-12 md:col-span-1',
  2: 'col-span-12 md:col-span-2',
  3: 'col-span-12 md:col-span-3',
  4: 'col-span-12 md:col-span-4',
  5: 'col-span-12 md:col-span-5',
  6: 'col-span-12 md:col-span-6',
  7: 'col-span-12 md:col-span-7',
  8: 'col-span-12 md:col-span-8',
  9: 'col-span-12 md:col-span-9',
  10: 'col-span-12 md:col-span-10',
  11: 'col-span-12 md:col-span-11',
  12: 'col-span-12 md:col-span-12',
}
function colSpan(w: number) {
  return COL_SPAN[Math.max(1, Math.min(12, w))] ?? 'col-span-12'
}

// Safe CSS custom property values — strip anything that could break out of the value context
function safeCssValue(v: string | null | undefined): string | undefined {
  if (!v) return undefined
  return v.replace(/[;{}()]/g, '').trim() || undefined
}
</script>

<template>
  <PageNotFound v-if="notFound" tutorial :path="route.path" />
  <div v-else class="min-h-screen bg-white">
    <!-- ── Toast ─────────────────────────────────────────────────────────────── -->
    <Transition name="fade">
      <div
        v-if="toast"
        class="fixed top-4 right-4 z-50 flex items-center gap-2 px-4 py-2.5 rounded-xl shadow-lg text-sm font-medium"
        :class="toast.type === 'ok' ? 'bg-green-600 text-white' : 'bg-red-600 text-white'"
        role="alert"
        aria-live="assertive"
      >
        <AppIcon :icon="toast.type === 'ok' ? 'check_circle' : 'error'" class="text-[16px]" />
        {{ toast.msg }}
      </div>
    </Transition>

    <!-- ── Sticky nav ─────────────────────────────────────────────────────────── -->
    <nav
      class="sticky top-0 z-20 bg-white/90 backdrop-blur-sm border-b border-gray-100"
      aria-label="Tutorial navigation"
    >
      <div class="max-w-4xl mx-auto px-6 h-12 flex items-center justify-between">
        <RouterLink
          to="/learn"
          class="flex items-center gap-1.5 text-sm text-gray-500 hover:text-gray-900 transition-colors"
        >
          <svg
            class="w-4 h-4"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
            aria-hidden="true"
          >
            <path
              d="M10 19l-7-7m0 0l7-7m-7 7h18"
              stroke-linecap="round"
              stroke-linejoin="round"
              stroke-width="2"
            />
          </svg>
          All tutorials
        </RouterLink>

        <div class="flex items-center gap-3">
          <!-- Progress pill -->
          <div v-if="!loading && blocks.length" class="flex items-center gap-2">
            <div
              class="w-20 h-1.5 rounded-full bg-gray-100 overflow-hidden"
              role="progressbar"
              :aria-valuenow="readPct"
              aria-valuemin="0"
              aria-valuemax="100"
              :aria-label="`Reading progress: ${readPct}%`"
            >
              <div
                class="h-full rounded-full bg-blue-500 transition-all duration-700"
                :style="{ width: `${readPct}%` }"
              />
            </div>
            <span class="text-xs text-gray-600 tabular-nums" aria-hidden="true"
              >{{ readPct }}%</span
            >
          </div>

          <!-- Edit button -->
          <RouterLink
            v-if="auth.hasRole('author', 'editor', 'admin') && tutorial"
            :to="`/builder/${tutorial.id}`"
            class="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium text-gray-600 border border-gray-200 hover:bg-gray-50 transition-colors"
          >
            <AppIcon icon="edit" class="text-[14px]" />
            Edit
          </RouterLink>
        </div>
      </div>

      <!-- Full-width thin progress bar -->
      <div
        class="h-0.5 bg-gray-100"
        role="progressbar"
        :aria-valuenow="readPct"
        aria-valuemin="0"
        aria-valuemax="100"
        aria-hidden="true"
      >
        <div
          class="h-full bg-blue-500 transition-all duration-700"
          :style="{ width: `${readPct}%` }"
        />
      </div>
    </nav>

    <!-- ── Loading skeleton ──────────────────────────────────────────────────── -->
    <div
      v-if="loading"
      class="mx-auto px-6 py-12"
      style="max-width: 56rem"
      aria-busy="true"
      aria-label="Loading tutorial"
    >
      <!-- Header skeleton -->
      <div class="mb-10 border-b border-gray-100 pb-10">
        <div class="flex gap-2 mb-5">
          <div class="h-5 w-20 rounded-full bg-gray-100 animate-pulse" />
          <div class="h-5 w-16 rounded-full bg-gray-100 animate-pulse" />
        </div>
        <div class="h-9 w-3/4 rounded-lg bg-gray-100 animate-pulse mb-3" />
        <div class="h-6 w-1/2 rounded-lg bg-gray-100 animate-pulse mb-4" />
        <div class="h-4 w-full rounded bg-gray-100 animate-pulse mb-2" />
        <div class="h-4 w-5/6 rounded bg-gray-100 animate-pulse" />
      </div>
      <!-- Block skeletons -->
      <div class="space-y-6">
        <div v-for="n in 4" :key="n" class="h-24 rounded-xl bg-gray-100 animate-pulse" />
      </div>
    </div>

    <template v-else-if="tutorial && pageTree">
      <SeriesBar
        v-if="series"
        :series="series"
        :tutorial-id="tutorial.id"
        :done="seriesDone"
        placement="top"
      />

      <!-- ── Article header ─────────────────────────────────────────────────────── -->
      <header
        class="mx-auto px-6 pt-12 pb-10 border-b border-gray-100"
        :style="{ maxWidth: pageTree?.canvas_max_width ?? '56rem' }"
      >
        <div class="flex flex-wrap items-center gap-2 mb-5">
          <span
            v-if="tutorial.category"
            class="text-xs font-medium px-2.5 py-1 rounded-full bg-blue-50 text-blue-700"
            >{{ tutorial.category }}</span
          >
          <span
            v-if="tutorial.metadata?.difficulty"
            class="text-xs font-medium px-2.5 py-1 rounded-full"
            :class="{
              'bg-green-50 text-green-700': tutorial.metadata.difficulty === 'beginner',
              'bg-yellow-50 text-yellow-700': tutorial.metadata.difficulty === 'intermediate',
              'bg-red-50 text-red-700': tutorial.metadata.difficulty === 'advanced',
            }"
            >{{ tutorial.metadata.difficulty }}</span
          >
          <span
            v-for="tag in tutorial.tags"
            :key="tag"
            class="text-xs px-2 py-0.5 rounded bg-gray-100 text-gray-700"
            >#{{ tag }}</span
          >
        </div>

        <h1 class="text-4xl font-bold text-gray-900 leading-tight mb-3 text-balance">
          {{ tutorial.title }}
        </h1>
        <p
          v-if="tutorial.subtitle"
          class="text-xl text-gray-500 mb-4 max-w-(--reading-measure) text-pretty"
        >
          {{ tutorial.subtitle }}
        </p>
        <p
          v-if="tutorial.description"
          class="text-gray-500 leading-relaxed mb-6 max-w-(--reading-measure) text-pretty"
        >
          {{ tutorial.description }}
        </p>

        <div class="flex flex-wrap items-center gap-4 text-xs text-gray-600">
          <span v-if="tutorial.published_at"
            >Published {{ formatDate(tutorial.published_at) }}</span
          >
          <span v-if="tutorial.metadata?.read_time_minutes">
            {{ tutorial.metadata.read_time_minutes }} min read
          </span>
          <!-- Resume indicator -->
          <span v-if="readPct >= 100" class="flex items-center gap-1 text-green-700">
            <AppIcon icon="check_circle" class="text-[13px]" aria-hidden="true" />
            Completed
          </span>
          <span v-else-if="resumedAt > 0" class="flex items-center gap-1 text-blue-700">
            <AppIcon icon="bookmark" class="text-[13px]" aria-hidden="true" />
            Resuming at {{ resumedAt }}%
          </span>
        </div>
      </header>

      <!-- ── Content blocks ────────────────────────────────────────────────────── -->
      <main
        class="mx-auto px-6 py-10 tutorial-canvas page-content"
        :style="{
          maxWidth: pageTree?.canvas_max_width ?? '56rem',
          '--tutorial-heading-font': safeCssValue(tutorial.theme?.heading_font) ?? undefined,
          '--tutorial-body-font': safeCssValue(tutorial.theme?.body_font) ?? undefined,
        }"
      >
        <div class="grid grid-cols-12 gap-x-4 gap-y-8">
          <div
            v-for="(block, index) in blocks"
            :key="block.id"
            :data-block-id="block.id"
            :data-order="index"
            :class="colSpan(block.grid.w)"
          >
            <ViewerBlock :block="block" :tutorial-id="tutorial.id" />
          </div>
        </div>
      </main>

      <!-- ── Completion footer ───────────────────────────────────────────────── -->
      <footer
        class="mx-auto px-6 py-14 border-t border-gray-100 text-center"
        :style="{ maxWidth: pageTree?.canvas_max_width ?? '56rem' }"
      >
        <div v-if="readPct >= 100" class="mb-6">
          <AppIcon
            icon="check_circle"
            class="text-4xl text-green-500 block mb-2"
            aria-hidden="true"
          />
          <p class="font-semibold text-gray-900">Tutorial complete!</p>
          <p class="text-sm text-gray-600 mt-1">Well done — you've read everything.</p>
        </div>
        <p v-else class="text-sm text-gray-600 mb-6">{{ readPct }}% read — keep going!</p>
        <div v-if="series" class="mb-8">
          <SeriesBar
            :series="series"
            :tutorial-id="tutorial.id"
            :done="seriesDone"
            placement="bottom"
          />
        </div>
        <RouterLink
          to="/learn"
          class="inline-flex items-center gap-2 px-6 py-2.5 rounded-xl bg-gray-900 text-white text-sm font-medium hover:bg-gray-700 transition-colors"
        >
          <svg
            class="w-4 h-4"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
            aria-hidden="true"
          >
            <path
              d="M10 19l-7-7m0 0l7-7m-7 7h18"
              stroke-linecap="round"
              stroke-linejoin="round"
              stroke-width="2"
            />
          </svg>
          Back to all tutorials
        </RouterLink>
      </footer>
    </template>

    <!-- ── 404 state ──────────────────────────────────────────────────────────── -->
    <div v-else-if="!loading" class="max-w-4xl mx-auto px-6 py-24 text-center">
      <AppIcon icon="menu_book" class="text-5xl text-gray-200 block mb-4" aria-hidden="true" />
      <p class="text-gray-500">
        This tutorial couldn’t be loaded. Check your connection and reload the page.
      </p>
      <RouterLink to="/learn" class="mt-4 inline-block text-blue-500 text-sm hover:underline"
        >Browse tutorials</RouterLink
      >
    </div>
  </div>
</template>

<style scoped>
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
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
  animation: pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite;
}
</style>
