<template>
  <div class="min-h-screen bg-b-surface font-sans text-b-ink">

    <!-- ══ TOP NAV ══════════════════════════════════════════════════════════════ -->
    <SiteNav />

    <!-- ══ FEATURED TUTORIAL BANNER ═════════════════════════════════════════════ -->
    <section v-if="featured" class="border-b border-b-border bg-b-card" @mouseenter="featPaused = true" @mouseleave="featPaused = false">
      <div class="max-w-content mx-auto px-7 pt-5 pb-5">

        <div class="flex items-center gap-3 mb-3.5">
          <span class="kicker">
            <span class="inline-block w-[5px] h-[5px] rounded-full mr-1.5" :style="{ background: 'var(--brand-primary)' }" />
            FEATURED · this week
          </span>
          <span class="flex-1 h-px bg-b-border" />
          <span class="font-mono text-[10.5px] text-b-muted tracking-wider">
            {{ String(featIndex + 1).padStart(2, '0') }}/{{ String(featuredTutorials.length).padStart(2, '0') }} · auto 5.5s
          </span>
        </div>

        <div class="grid learn-feat-grid gap-6">

          <!-- LEFT: featured tutorial details -->
          <article class="flex flex-col">
            <div class="flex items-center gap-2 mb-3">
              <code class="font-mono text-[10px] font-semibold text-b-faint tracking-wider">
                TUT-{{ String(featIndex + 1).padStart(3, '0') }}
              </code>
              <span class="h-px flex-1 bg-b-border" />
              <span v-if="featured.category"
                class="text-[10.5px] font-bold px-2 py-0.5 rounded"
                :style="{ color: categoryColor(featured.category), background: categoryColor(featured.category) + '18' }">
                {{ featured.category }}
              </span>
              <span v-if="difficultyLabel(featured)"
                class="text-[10px] font-semibold px-1.5 py-0.5 rounded border"
                :style="{ color: difficultyColor(featured), borderColor: difficultyColor(featured) + '40' }">
                {{ difficultyLabel(featured) }}
              </span>
            </div>

            <h1 class="display text-[28px] font-bold leading-snug text-b-ink mb-2 banner-fade" :key="featured.id">
              {{ featured.title }}
            </h1>
            <p class="text-[13.5px] text-b-muted leading-relaxed mb-5 line-clamp-2">{{ featured.description }}</p>

            <div class="flex items-center gap-4 mb-5">
              <RouterLink
                :to="`/tutorial/${featured.slug}`"
                class="inline-flex items-center gap-2 px-4 py-2 rounded-brand text-[13px] font-semibold text-white no-underline"
                :style="{ background: 'var(--brand-primary)' }">
                Open tutorial →
              </RouterLink>
              <span class="font-mono text-[11px] text-b-faint">/tutorial/{{ featured.slug }}</span>
            </div>

            <div class="flex items-center gap-3 mt-auto pt-3 border-t border-b-border font-mono text-[11px] text-b-faint">
              <span>{{ featured.author_name ?? 'author' }}</span>
              <span class="text-b-border">·</span>
              <span v-if="fmtMins(featured)">{{ fmtMins(featured) }}</span>
              <span v-if="fmtMins(featured)" class="text-b-border">·</span>
              <span>{{ fmtDate(featured.published_at ?? null) }}</span>
            </div>
          </article>

          <!-- RIGHT: media placeholder + queue -->
          <div class="flex flex-col gap-3">
            <!-- media slot -->
            <div class="rounded-brand overflow-hidden border border-b-border bg-b-surface flex-1 min-h-[140px] flex items-center justify-center relative">
              <div class="absolute inset-0"
                   :style="{ background: `linear-gradient(135deg, ${categoryColor(featured.category)}22, ${categoryColor(featured.category)}44)` }" />
              <span class="display text-[52px] font-extrabold uppercase leading-none relative"
                    :style="{ color: categoryColor(featured.category) + 'cc' }">
                {{ (featured.category || 'TL').slice(0, 4) }}
              </span>
            </div>

            <!-- queue -->
            <div class="flex flex-col gap-1">
              <p class="font-mono text-[9.5px] text-b-faint tracking-wider mb-1">queue · click to jump</p>
              <button
                v-for="(t, i) in queueItems"
                :key="t.id"
                class="flex items-center gap-2.5 px-3 py-2 rounded-brand border text-left transition-colors w-full"
                :class="i === featIndex ? 'bg-b-ink text-white border-b-ink' : 'bg-b-card border-b-border text-b-muted hover:border-b-border2 hover:text-b-ink'"
                @click="goFeat(i)"
              >
                <span class="font-mono text-[9.5px] w-3 shrink-0" :class="i === featIndex ? 'text-white/60' : 'text-b-faint'">
                  {{ i === featIndex ? '▶' : String(i + 1) }}
                </span>
                <span class="flex-1 text-[11.5px] font-medium leading-snug line-clamp-1">{{ t.title }}</span>
                <span class="font-mono text-[10px] shrink-0" :class="i === featIndex ? 'text-white/70' : 'text-b-faint'">
                  {{ t.category }}
                  <template v-if="i === featIndex"> · NOW</template>
                </span>
              </button>
            </div>

            <!-- progress bar + prev/next -->
            <div class="flex items-center gap-2">
              <button class="font-mono text-[10.5px] text-b-faint hover:text-b-ink transition-colors px-1" @click="featPrev">prev</button>
              <div class="flex-1 h-px bg-b-border overflow-hidden rounded">
                <div class="h-full feat-prog" :key="featIndex" :style="{ background: 'var(--brand-primary)' }" />
              </div>
              <button class="font-mono text-[10.5px] text-b-faint hover:text-b-ink transition-colors px-1" @click="featNext">next</button>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ══ MAIN LAYOUT: sidebar + content ═══════════════════════════════════════ -->
    <div class="max-w-content mx-auto px-7 py-8 grid learn-layout-grid gap-8">

      <!-- ── LEFT SIDEBAR ─────────────────────────────────────────────────────── -->
      <aside class="flex flex-col gap-1.5">
        <p class="font-mono text-[9.5px] font-bold tracking-[.12em] text-b-muted uppercase mb-2">disciplines</p>

        <button
          class="flex items-center gap-2 px-3 py-2 rounded-brand border text-left text-[12.5px] font-medium transition-colors w-full"
          :class="trackFilter === null ? 'bg-b-ink text-white border-b-ink' : 'bg-b-card text-b-muted border-b-border hover:border-b-border2 hover:text-b-ink'"
          @click="setTrack(null)"
        >
          <span class="flex-1">all tutorials</span>
          <span class="font-mono text-[10px] px-1.5 py-px rounded"
                :class="trackFilter === null ? 'bg-white/20 text-white' : 'bg-b-surface2 text-b-muted'">
            {{ total }}
          </span>
        </button>

        <button
          v-for="cat in categories"
          :key="cat"
          class="flex items-center gap-2 px-3 py-2 rounded-brand border text-left text-[12.5px] font-medium transition-colors w-full group"
          :class="trackFilter === cat ? 'bg-b-ink text-white border-b-ink' : 'bg-b-card text-b-muted border-b-border hover:border-b-border2 hover:text-b-ink'"
          @click="setTrack(cat)"
        >
          <span class="w-1.5 h-1.5 rounded-full shrink-0" :style="{ background: categoryColor(cat) }" />
          <span class="flex-1">{{ cat }}</span>
          <svg class="w-3 h-3 shrink-0 opacity-40" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 18 15 12 9 6"/></svg>
        </button>
      </aside>

      <!-- ── RIGHT CONTENT ─────────────────────────────────────────────────────── -->
      <main>
        <!-- header row -->
        <div class="flex items-start justify-between mb-4">
          <div>
            <p class="font-mono text-[10.5px] text-b-faint mb-1">/ learn</p>
            <h2 class="display text-[22px] font-bold text-b-ink">{{ trackFilter ? trackFilter : 'All tutorials' }}</h2>
            <p class="text-[12.5px] text-b-muted mt-0.5">
              {{ trackFilter ? `${total} tutorial${total === 1 ? '' : 's'} in ${trackFilter}` : `Across ${categories.length} disciplines.` }}
            </p>
          </div>
          <div class="font-mono text-[10.5px] text-b-faint text-right">
            <span>{{ rangeStart }}–{{ rangeEnd }} of {{ total }}</span><br>
            <span>page {{ String(page).padStart(2,'0') }}/{{ String(Math.max(totalPages,1)).padStart(2,'0') }}</span>
          </div>
        </div>

        <!-- error banner -->
        <div v-if="error" class="mb-4 flex items-center gap-3 px-4 py-3 rounded-brand border border-red-200 bg-red-50 text-red-700 text-[13px]">
          <svg class="w-4 h-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
          <span class="flex-1">{{ error }}</span>
          <button
            class="font-mono text-[11px] font-semibold underline hover:no-underline"
            @click="loadTutorials">
            Retry
          </button>
          <button class="ml-1 opacity-60 hover:opacity-100" @click="error = null">✕</button>
        </div>

        <!-- loading skeletons -->
        <div v-if="loading" class="grid grid-cols-3 gap-4 mb-6">
          <div v-for="n in 6" :key="n" class="bg-b-card border border-b-border rounded-brand p-4 flex flex-col gap-3 animate-pulse">
            <div class="h-2 bg-b-surface2 rounded w-2/5" />
            <div class="h-4 bg-b-surface2 rounded w-4/5" />
            <div class="h-3 bg-b-surface2 rounded" />
            <div class="h-3 bg-b-surface2 rounded w-3/4" />
          </div>
        </div>

        <!-- empty state -->
        <div v-else-if="tutorials.length === 0 && !error" class="flex flex-col items-center justify-center py-20 gap-3 text-b-faint">
          <p class="text-[13px]">No tutorials in this track yet.</p>
        </div>

        <!-- tutorial grid -->
        <div v-else class="grid grid-cols-3 gap-4 mb-6">
          <RouterLink
            v-for="(t, i) in tutorials"
            :key="t.id"
            :to="`/tutorial/${t.slug}`"
            class="bg-b-card border border-b-border rounded-brand overflow-hidden flex flex-col no-underline text-b-ink hover:border-b-border2 hover:shadow-sm transition-all group"
          >
            <!-- colour strip -->
            <div class="h-1.5 w-full" :style="{ background: categoryColor(t.category) }" />

            <div class="p-4 flex flex-col flex-1">
              <div class="flex items-center justify-between mb-2">
                <span class="text-[10px] font-bold px-1.5 py-0.5 rounded"
                      :style="{ color: categoryColor(t.category), background: categoryColor(t.category) + '18' }">
                  {{ t.category || 'Tutorial' }}
                </span>
                <code class="font-mono text-[9px] text-b-faint tracking-wider">
                  TUT-{{ String((page - 1) * perPage + i + 1).padStart(3, '0') }}
                </code>
              </div>
              <h3 class="text-[13.5px] font-semibold leading-snug text-b-ink mb-2 line-clamp-2">{{ t.title }}</h3>
              <p class="text-[12px] text-b-muted leading-relaxed line-clamp-2 flex-1 mb-4">{{ t.description }}</p>
              <div class="flex items-center gap-2 pt-3 border-t border-b-surface2 mt-auto">
                <span v-if="difficultyLabel(t)"
                  class="text-[10px] font-semibold px-1.5 py-0.5 rounded border"
                  :style="{ color: difficultyColor(t), borderColor: difficultyColor(t) + '40' }">
                  {{ difficultyLabel(t) }}
                </span>
                <span v-if="fmtMins(t)" class="font-mono text-[10.5px] text-b-faint ml-auto">{{ fmtMins(t) }}</span>
                <span class="font-mono text-[11px] font-semibold ml-auto" :style="{ color: 'var(--brand-primary)' }">Open →</span>
              </div>
            </div>
          </RouterLink>
        </div>

        <!-- pagination -->
        <div v-if="totalPages > 1" class="flex items-center gap-1">
          <button
            class="px-3 py-1.5 rounded-lg border border-b-border bg-b-card text-[12px] font-medium text-b-muted hover:border-b-border2 hover:text-b-ink transition-colors disabled:opacity-30 disabled:cursor-not-allowed"
            :disabled="page === 1"
            @click="changePage(page - 1)">
            prev
          </button>
          <template v-for="p in pageWindow" :key="String(p)">
            <span v-if="p === '...'" class="w-8 py-1.5 text-center text-[12px] text-b-faint">…</span>
            <button
              v-else
              class="w-8 py-1.5 rounded-lg border text-[12px] font-medium transition-colors"
              :class="p === page ? 'bg-b-ink text-white border-b-ink' : 'bg-b-card text-b-muted border-b-border hover:border-b-border2 hover:text-b-ink'"
              @click="changePage(p as number)">
              {{ String(p).padStart(2,'0') }}
            </button>
          </template>
          <button
            class="px-3 py-1.5 rounded-lg border border-b-border bg-b-card text-[12px] font-medium text-b-muted hover:border-b-border2 hover:text-b-ink transition-colors disabled:opacity-30 disabled:cursor-not-allowed"
            :disabled="page === totalPages"
            @click="changePage(page + 1)">
            next
          </button>
          <span class="ml-3 font-mono text-[10.5px] text-b-faint">
            {{ total }} result{{ total === 1 ? '' : 's' }} · {{ perPage }} per page
          </span>
        </div>
      </main>
    </div>

    <!-- ══ FOOTER ════════════════════════════════════════════════════════════════ -->
    <footer class="bg-b-card border-t border-b-border">
      <div class="max-w-content mx-auto px-7 pt-9 pb-0 grid learn-footer-grid gap-8">

        <div>
          <div class="flex items-center gap-2 mb-3">
            <svg width="20" height="20" viewBox="0 0 22 22">
              <rect x="1" y="1" width="20" height="20" rx="4" :style="{ fill: 'var(--brand-primary)' }" />
              <path d="M6 11 L10 15 L16 7" fill="none" stroke="white" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
            <span class="display font-semibold text-[15px] text-b-ink">techlearn</span>
          </div>
          <p class="text-[12px] text-b-muted leading-relaxed mb-4 max-w-55">
            Internal engineering library. Self-hosted, single-org, built for our team — no SaaS, no telemetry.
          </p>
          <div class="inline-flex items-center gap-2 px-3 py-2 rounded-brand border border-b-border bg-b-surface">
            <span class="w-1.5 h-1.5 rounded-full bg-emerald-500 shrink-0" />
            <span class="font-mono text-[10.5px] font-bold" style="color: #1e9a4a;">STATUS · operational</span>
          </div>
        </div>

        <div>
          <p class="font-mono text-[9.5px] font-bold tracking-[.12em] text-b-muted uppercase mb-4">LEARN</p>
          <div class="flex flex-col gap-2.5">
            <RouterLink to="/learn" class="text-[12px] text-b-ink2 hover:text-b-ink transition-colors no-underline before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Tutorials</RouterLink>
            <RouterLink to="/learn" class="text-[12px] text-b-ink2 hover:text-b-ink transition-colors no-underline before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Tracks</RouterLink>
            <span class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Quizzes</span>
            <span class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Authors</span>
            <span class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Changelog</span>
          </div>
        </div>

        <div>
          <p class="font-mono text-[9.5px] font-bold tracking-[.12em] text-b-muted uppercase mb-4">AUTHORING</p>
          <div class="flex flex-col gap-2.5">
            <RouterLink v-if="auth.role && ['author','editor','admin'].includes(auth.role ?? '')"
              to="/builder/new" class="text-[12px] text-b-ink2 hover:text-b-ink transition-colors no-underline before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Builder</RouterLink>
            <span v-else class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Builder</span>
            <span class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Block reference</span>
            <span class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Style guide</span>
            <span class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Submit</span>
            <span class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Workflow</span>
          </div>
        </div>

        <div>
          <p class="font-mono text-[9.5px] font-bold tracking-[.12em] text-b-muted uppercase mb-4">PLATFORM</p>
          <div class="flex flex-col gap-2.5">
            <span class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Status page</span>
            <span class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">API reference</span>
            <RouterLink v-if="auth.role === 'admin'" to="/admin/mqtt"
              class="text-[12px] text-b-ink2 hover:text-b-ink transition-colors no-underline before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">MQTT bridges</RouterLink>
            <span v-else class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">MQTT bridges</span>
            <RouterLink v-if="auth.role === 'admin'" to="/admin/assets"
              class="text-[12px] text-b-ink2 hover:text-b-ink transition-colors no-underline before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Assets</RouterLink>
            <span v-else class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Assets</span>
            <RouterLink v-if="auth.role === 'admin'" to="/admin/theme"
              class="text-[12px] text-b-ink2 hover:text-b-ink transition-colors no-underline before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Theme</RouterLink>
            <span v-else class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Theme</span>
          </div>
        </div>

        <div>
          <p class="font-mono text-[9.5px] font-bold tracking-[.12em] text-b-muted uppercase mb-4">HELP</p>
          <div class="flex flex-col gap-2.5">
            <span class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Shortcuts</span>
            <span class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Report bug</span>
            <RouterLink v-if="auth.role === 'admin'" to="/admin"
              class="text-[12px] text-b-ink2 hover:text-b-ink transition-colors no-underline before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Contact admin</RouterLink>
            <span v-else class="text-[12px] text-b-faint cursor-default before:content-['›'] before:text-b-faint before:mr-1.5 before:font-mono">Contact admin</span>
          </div>
        </div>
      </div>

      <div class="border-t border-b-border bg-b-surface mt-8">
        <div class="max-w-content mx-auto px-7 h-10 flex items-center justify-between font-mono text-[10.5px] text-b-faint">
          <span>© {{ currentYear }} techlearn · self-hosted · single-org</span>
          <div class="flex items-center gap-3">
            <span class="hover:text-b-ink cursor-default transition-colors">privacy</span>
            <span class="hover:text-b-ink cursor-default transition-colors">terms</span>
            <span class="hover:text-b-ink cursor-default transition-colors">a11y</span>
            <span class="px-1.5 py-0.5 border border-b-border rounded text-[9.5px] font-semibold tracking-wider">EN</span>
          </div>
        </div>
      </div>
    </footer>

  </div>
</template>


<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { RouterLink } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import api from '@/composables/useApi'
import type { Tutorial } from '@/types/tutorial'
import SiteNav from '@/components/SiteNav.vue'

const auth = useAuthStore()

// ── State ──────────────────────────────────────────────────────────────────────

const tutorials         = ref<Tutorial[]>([])
const featuredTutorials = ref<Tutorial[]>([])
const categories        = ref<string[]>([])
const total             = ref(0)
const loading           = ref(true)
const error             = ref<string | null>(null)
const trackFilter       = ref<string | null>(null)
const page              = ref(1)
const perPage           = 6
const currentYear       = new Date().getFullYear()

// ── Featured carousel ─────────────────────────────────────────────────────────

const featIndex  = ref(0)
const featPaused = ref(false)
let   featTimer: number | undefined
const FEAT_INTERVAL = 5500

const queueItems = computed(() => featuredTutorials.value.slice(0, 5))
const featured   = computed(() => queueItems.value[featIndex.value] ?? null)

function featStart() {
  featStop()
  if (!featPaused.value)
    featTimer = window.setInterval(featNext, FEAT_INTERVAL)
}
function featStop()  { if (featTimer) clearInterval(featTimer) }
function featNext()  { featIndex.value = (featIndex.value + 1) % Math.max(queueItems.value.length, 1); featStart() }
function featPrev()  { featIndex.value = (featIndex.value - 1 + Math.max(queueItems.value.length, 1)) % Math.max(queueItems.value.length, 1); featStart() }
function goFeat(i: number) { featIndex.value = i; featStart() }

// ── Category colours ───────────────────────────────────────────────────────────

const PALETTE = ['#2e62e8', '#7c3aed', '#dc2626', '#1e9a4a', '#d97706', '#0891b2', '#db2777', '#059669']

const categoryColorMap = computed<Record<string, string>>(() => {
  const map: Record<string, string> = {}
  categories.value.forEach((cat, i) => {
    map[cat.toLowerCase()] = PALETTE[i % PALETTE.length]
  })
  return map
})

function categoryColor(cat: string): string {
  return categoryColorMap.value[(cat ?? '').toLowerCase()] ?? PALETTE[0]
}

// ── Pagination ─────────────────────────────────────────────────────────────────

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / perPage)))
const rangeStart = computed(() => total.value ? (page.value - 1) * perPage + 1 : 0)
const rangeEnd   = computed(() => Math.min(page.value * perPage, total.value))

const pageWindow = computed<(number | '...')[]>(() => {
  const t = totalPages.value
  const cur = page.value
  if (t <= 7) return Array.from({ length: t }, (_, i) => i + 1)
  const pages: (number | '...')[] = [1]
  if (cur > 3) pages.push('...')
  for (let p = Math.max(2, cur - 1); p <= Math.min(t - 1, cur + 1); p++) pages.push(p)
  if (cur < t - 2) pages.push('...')
  pages.push(t)
  return pages
})

// ── Helpers ────────────────────────────────────────────────────────────────────

function fmtMins(t: Tutorial): string {
  const m = t.metadata?.read_time_minutes
  return m ? `${m} min` : ''
}

function fmtDate(iso: string | null): string {
  if (!iso) return ''
  return new Date(iso).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' })
}

function difficultyLabel(t: Tutorial): string {
  return t.metadata?.difficulty ?? ''
}

function difficultyColor(t: Tutorial): string {
  const d = difficultyLabel(t)
  if (d === 'beginner')     return '#1e9a4a'
  if (d === 'intermediate') return '#d97706'
  if (d === 'advanced')     return '#dc2626'
  return 'var(--b-faint)'
}

// ── Data fetching ──────────────────────────────────────────────────────────────

async function loadTutorials() {
  loading.value = true
  error.value   = null
  try {
    const res = await api.get<{ data: Tutorial[]; meta: { total: number } }>(
      '/tutorials/published',
      { params: { page: page.value, per_page: perPage, ...(trackFilter.value ? { category: trackFilter.value } : {}) } },
    )
    tutorials.value = res.data.data
    total.value     = res.data.meta.total
  } catch {
    error.value = 'Failed to load tutorials. Please try again.'
  } finally {
    loading.value = false
  }
}

async function loadCategories() {
  try {
    const res = await api.get<{ data: Tutorial[] }>(
      '/tutorials/published',
      { params: { per_page: 100 } },
    )
    const all = res.data.data
    featuredTutorials.value = all.slice(0, 5)
    const cats = all.map(t => t.category).filter(Boolean)
    categories.value = [...new Set(cats)].sort()
  } catch {
    // sidebar and carousel degrade gracefully
  }
}

function setTrack(cat: string | null) {
  trackFilter.value = cat
  page.value = 1
  loadTutorials()
}

function changePage(n: number) {
  page.value = n
  window.scrollTo({ top: 0, behavior: 'smooth' })
  loadTutorials()
}

// ── Lifecycle ──────────────────────────────────────────────────────────────────

onMounted(async () => {
  document.title = 'Learn · techlearn'
  await Promise.all([loadTutorials(), loadCategories()])
  featStart()
})

onUnmounted(() => {
  featStop()
})
</script>


<style scoped>
/* Grid layouts */
.learn-feat-grid   { grid-template-columns: 1fr 340px; }
.learn-layout-grid { grid-template-columns: 200px 1fr; }
.learn-footer-grid { grid-template-columns: 1.6fr repeat(4, 1fr); }

/* Animations */
.banner-fade { animation: bf .45s ease both; }
.feat-prog   { animation: fp 5.5s linear forwards; width: 0; }
@keyframes bf { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: none; } }
@keyframes fp { from { width: 0; } to { width: 100%; } }

.line-clamp-1 { display: -webkit-box; -webkit-line-clamp: 1; -webkit-box-orient: vertical; overflow: hidden; }
.line-clamp-2 { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }

@keyframes pulse { 0%,100% { opacity:1 } 50% { opacity:.45 } }
.animate-pulse { animation: pulse 1.5s ease-in-out infinite; }

@media (max-width: 1024px) {
  .learn-feat-grid   { grid-template-columns: 1fr; }
  .learn-layout-grid { grid-template-columns: 1fr; }
  .learn-footer-grid { grid-template-columns: repeat(2, 1fr); }
  .grid.grid-cols-3  { grid-template-columns: repeat(2, 1fr); }
}
@media (max-width: 640px) {
  .learn-footer-grid { grid-template-columns: 1fr; }
  .grid.grid-cols-3  { grid-template-columns: 1fr; }
}
</style>
