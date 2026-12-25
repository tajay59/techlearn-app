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
import SiteLogo from '@/components/SiteLogo.vue'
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
  <div v-else class="min-h-screen bg-b-card font-sans text-b-ink">
    <!-- ── Sticky nav ─────────────────────────────────────────────────────────── -->
    <nav class="sticky top-0 z-20 bg-b-card" aria-label="Tutorial navigation">
      <div
        class="mx-auto flex h-14 max-w-content items-center justify-between gap-3 px-4 sm:px-5 md:px-7"
      >
        <div class="flex min-w-0 items-center gap-3">
          <RouterLink
            to="/"
            class="-m-1 hidden shrink-0 rounded-brand p-1 sm:block"
            aria-label="techlearn home page"
          >
            <SiteLogo :word="false" />
          </RouterLink>
          <RouterLink to="/learn" class="btn btn-quiet btn-sm -ml-2.5 sm:ml-0">
            <AppIcon icon="arrow_back" size="16" />
            All tutorials
          </RouterLink>
        </div>

        <div class="flex shrink-0 items-center gap-4">
          <span
            v-if="!loading && blocks.length"
            class="font-mono text-[12px] tabular-nums text-b-muted"
            role="progressbar"
            :aria-valuenow="readPct"
            aria-valuemin="0"
            aria-valuemax="100"
            :aria-label="`Reading progress: ${readPct}%`"
            ><span aria-hidden="true">{{ readPct }}%</span></span
          >
          <RouterLink
            v-if="auth.hasRole('author', 'editor', 'admin') && tutorial"
            :to="`/builder/${tutorial.id}`"
            class="btn btn-sm"
          >
            <AppIcon icon="edit" size="14" />
            Edit
          </RouterLink>
        </div>
      </div>

      <!-- How far the reader is, along the header's lower edge -->
      <div class="h-0.5 bg-b-border" aria-hidden="true">
        <div
          class="h-full bg-brand transition-[width] duration-500 motion-reduce:transition-none"
          :style="{ width: `${readPct}%` }"
        />
      </div>
    </nav>

    <!-- ── Loading skeleton ──────────────────────────────────────────────────── -->
    <div
      v-if="loading"
      class="mx-auto px-4 py-10 sm:px-6 md:py-14"
      style="max-width: 56rem"
      aria-busy="true"
      aria-label="Loading tutorial"
    >
      <div class="skeleton h-4 w-40 animate-pulse" />
      <div class="skeleton mt-5 h-11 w-3/4 animate-pulse" />
      <div class="skeleton mt-4 h-5 w-1/2 animate-pulse" />
      <div class="mt-14 space-y-6">
        <div v-for="n in 4" :key="n" class="skeleton h-24 animate-pulse" />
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
        class="mx-auto px-4 pt-10 pb-8 sm:px-6 md:pt-14 md:pb-10"
        :style="{ maxWidth: pageTree?.canvas_max_width ?? '56rem' }"
      >
        <h1
          class="display text-[34px] font-semibold leading-[1.1] text-balance md:text-[52px] md:leading-[1.04]"
        >
          {{ tutorial.title }}
        </h1>
        <p
          v-if="tutorial.subtitle"
          class="mt-4 max-w-(--reading-measure) text-[18px] leading-[1.5] text-b-ink2 text-pretty md:text-[20px]"
        >
          {{ tutorial.subtitle }}
        </p>
        <p
          v-if="tutorial.description"
          class="mt-3 max-w-(--reading-measure) text-[16px] leading-[1.55] text-b-muted text-pretty"
        >
          {{ tutorial.description }}
        </p>

        <!-- The facts, as data: a hairline above, mono, one row that wraps -->
        <div
          class="mt-8 flex flex-wrap items-center gap-x-5 gap-y-2 border-t border-b-border pt-4 font-mono text-[12px] text-b-muted"
        >
          <span v-if="tutorial.category" class="font-medium text-b-ink">{{
            tutorial.category
          }}</span>
          <span v-if="tutorial.metadata?.difficulty">{{ tutorial.metadata.difficulty }}</span>
          <span v-if="tutorial.metadata?.read_time_minutes">
            {{ tutorial.metadata.read_time_minutes }} min read
          </span>
          <span v-if="tutorial.published_at"
            >Published {{ formatDate(tutorial.published_at) }}</span
          >
          <span v-for="tag in tutorial.tags" :key="tag">#{{ tag }}</span>
          <span v-if="readPct >= 100" class="flex items-center gap-1 text-st-success">
            <AppIcon icon="check_circle" size="14" aria-hidden="true" />
            Completed
          </span>
          <span v-else-if="resumedAt > 0" class="flex items-center gap-1 text-brand">
            <AppIcon icon="bookmark" size="14" aria-hidden="true" />
            Resuming at {{ resumedAt }}%
          </span>
        </div>
      </header>

      <!-- ── Content blocks ────────────────────────────────────────────────────── -->
      <main
        class="tutorial-canvas mx-auto px-4 pt-2 pb-14 sm:px-6"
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
      <footer class="border-t border-b-border bg-b-surface">
        <div
          class="mx-auto px-4 py-10 sm:px-6 md:py-12"
          :style="{ maxWidth: pageTree?.canvas_max_width ?? '56rem' }"
        >
          <div v-if="readPct >= 100" class="flex items-start gap-3">
            <AppIcon
              icon="check_circle"
              size="24"
              class="mt-0.5 shrink-0 text-st-success"
              aria-hidden="true"
            />
            <div>
              <p class="display text-[20px] font-semibold leading-[1.3]">Tutorial complete!</p>
              <p class="mt-1 text-[14px] text-b-muted">Well done — you've read everything.</p>
            </div>
          </div>
          <p v-else class="text-[14px] text-b-muted">{{ readPct }}% read — keep going!</p>
          <div v-if="series" class="mt-8">
            <SeriesBar
              :series="series"
              :tutorial-id="tutorial.id"
              :done="seriesDone"
              placement="bottom"
            />
          </div>
          <RouterLink to="/learn" class="btn btn-primary mt-6 min-h-10">
            <AppIcon icon="arrow_back" size="16" />
            Back to all tutorials
          </RouterLink>
        </div>
      </footer>
    </template>

    <!-- ── Couldn't load ─────────────────────────────────────────────────────── -->
    <div v-else-if="!loading" class="mx-auto px-4 py-20 sm:px-6" style="max-width: 56rem">
      <p class="max-w-(--reading-measure) text-[16px]" role="alert">
        This tutorial couldn’t be loaded. Check your connection and reload the page.
      </p>
      <RouterLink to="/learn" class="btn mt-5">Browse tutorials</RouterLink>
    </div>
  </div>
</template>
