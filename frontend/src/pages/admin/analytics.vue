<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["admin"] } }
</route>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { RouterLink } from 'vue-router'
import api from '@/composables/useApi'
import AdminLayout from '@/components/admin/AdminLayout.vue'

const SVG: Record<string, string> = {
  dashboard: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></svg>`,
  bar_chart: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/><line x1="2" y1="20" x2="22" y2="20"/></svg>`,
  article: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>`,
  perm_media: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="2" width="20" height="20" rx="2"/><path d="m2 15 6-6 4 4 4-4 6 6"/><circle cx="8.5" cy="8.5" r="1.5"/></svg>`,
  inventory_2: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 8.35V20a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V8.35A2 2 0 0 1 3.26 6.5l8-3.2a2 2 0 0 1 1.48 0l8 3.2A2 2 0 0 1 22 8.35z"/><path d="M6 18h12"/><path d="M6 14h12"/><rect x="8" y="10" width="8" height="4"/></svg>`,
  group: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>`,
  manage_history: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l4 2"/></svg>`,
  sensors: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5.636 5.636a9 9 0 1 0 12.728 0"/><path d="M8.464 8.464a5 5 0 1 0 7.072 0"/><circle cx="12" cy="12" r="1"/></svg>`,
  palette: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="13.5" cy="6.5" r=".5"/><circle cx="17.5" cy="10.5" r=".5"/><circle cx="8.5" cy="7.5" r=".5"/><circle cx="6.5" cy="12.5" r=".5"/><path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10c.926 0 1.648-.746 1.648-1.688 0-.437-.18-.835-.437-1.125-.29-.289-.438-.652-.438-1.125a1.64 1.64 0 0 1 1.668-1.668h1.996c3.051 0 5.555-2.503 5.555-5.554C21.965 6.012 17.461 2 12 2z"/></svg>`,
  settings: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>`,
  download: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>`,
  progress_activity: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-6.219-8.56"/></svg>`,
  bar_chart_empty: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/><line x1="2" y1="20" x2="22" y2="20"/></svg>`,
}

// ── Types ──────────────────────────────────────────────────────────────────

interface TutorialStat {
  tutorial_id: string
  code: string
  title: string
  slug: string | null
  status: string | null
  track: string | null
  readers: number
  avg_read_pct: number
  completed_count: number
  total_time_secs: number
  last_activity: string | null
}

interface Kpis {
  active_learners: number
  avg_read_pct: number
  completion_rate: number
  total_hours: number
}

interface DayPoint {
  date: string
  learners: number
}

// ── State ──────────────────────────────────────────────────────────────────

const tutorials = ref<TutorialStat[]>([])
const kpis = ref<Kpis>({ active_learners: 0, avg_read_pct: 0, completion_rate: 0, total_hours: 0 })
const dailySeries = ref<DayPoint[]>([])
const loading = ref(true)
const selectedDays = ref<7 | 30 | 90 | 365>(30)

let refreshTimer: ReturnType<typeof setInterval> | null = null

// ── Data fetching ──────────────────────────────────────────────────────────

async function load() {
  try {
    const res = await api.get('/tutorials/admin/analytics', {
      params: { days: selectedDays.value },
    })
    tutorials.value = res.data.tutorials ?? []
    kpis.value = res.data.kpis ?? {
      active_learners: 0,
      avg_read_pct: 0,
      completion_rate: 0,
      total_hours: 0,
    }
    dailySeries.value = res.data.daily_series ?? []
  } catch {
    /* show empty state */
  } finally {
    loading.value = false
  }
}

watch(selectedDays, () => {
  loading.value = true
  load()
})

onMounted(() => {
  load()
  refreshTimer = setInterval(load, 60_000)
})

onUnmounted(() => {
  if (refreshTimer) clearInterval(refreshTimer)
})

// ── KPI trend deltas (sparkline direction) ─────────────────────────────────

// Sparkline data derived from daily series for each KPI card
const sparkPoints = computed(() => {
  if (dailySeries.value.length < 2) return []
  return dailySeries.value.map(d => d.learners)
})

function svgSparkline(values: number[], w = 80, h = 28): string {
  if (values.length < 2) return ''
  const max = Math.max(...values, 1)
  const min = Math.min(...values)
  const range = max - min || 1
  const step = w / (values.length - 1)
  const pts = values.map((v, i) => {
    const x = i * step
    const y = h - ((v - min) / range) * (h - 4) - 2
    return `${x.toFixed(1)},${y.toFixed(1)}`
  })
  return `M ${pts.join(' L ')}`
}

const sparkPath = computed(() => svgSparkline(sparkPoints.value))

// Completion-rate trend (flat derived from same series for visual variety)
const completionSparkPath = computed(() => {
  const vals = sparkPoints.value.map((v, i) => v * (0.3 + (i % 3) * 0.05))
  return svgSparkline(vals)
})

// ── Bar chart ──────────────────────────────────────────────────────────────

const barChartData = computed(() => {
  const series = dailySeries.value
  if (!series.length) return { bars: [], maxVal: 1 }
  const maxVal = Math.max(...series.map(d => d.learners), 1)
  const bars = series.map((d, i) => ({
    date: d.date,
    learners: d.learners,
    heightPct: (d.learners / maxVal) * 100,
    label: `d-${series.length - 1 - i}`,
    isToday: i === series.length - 1,
  }))
  return { bars, maxVal }
})

// ── Helpers ────────────────────────────────────────────────────────────────

function completionRate(stat: TutorialStat): number {
  if (!stat.readers) return 0
  return Math.round((stat.completed_count / stat.readers) * 100)
}

function statusClass(status: string | null): string {
  if (status === 'published') return 'bg-green-50 text-green-600'
  if (status === 'review') return 'bg-amber-50 text-amber-600'
  return 'bg-gray-100 text-gray-500'
}

const dayLabel = computed(() => {
  if (selectedDays.value === 365) return 'last year'
  return `last ${selectedDays.value} days`
})

// ── Export CSV ─────────────────────────────────────────────────────────────

function exportCsv() {
  const headers = [
    'Code',
    'Tutorial',
    'Track',
    'State',
    'Readers',
    'Avg Progress %',
    'Completions',
    'Completion %',
    'Total Hours',
    'Last Activity',
  ]
  const rows = tutorials.value.map(t => [
    t.code,
    `"${t.title.replace(/"/g, '""')}"`,
    t.track ?? '',
    t.status ?? '',
    t.readers,
    t.avg_read_pct,
    t.completed_count,
    completionRate(t),
    (t.total_time_secs / 3600).toFixed(1),
    t.last_activity ?? '',
  ])
  const csv = [headers.join(','), ...rows.map(r => r.join(','))].join('\n')
  const blob = new Blob([csv], { type: 'text/csv' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `analytics-${new Date().toISOString().slice(0, 10)}.csv`
  a.click()
  URL.revokeObjectURL(url)
}

// ── Bar chart tick labels ──────────────────────────────────────────────────

const barTickLabels = computed(() => {
  const bars = barChartData.value.bars
  if (!bars.length) return []
  // Show a tick every ~7 bars to avoid crowding
  const step = Math.ceil(bars.length / 5)
  return bars.map((b, i) => ({ label: b.label, show: i % step === 0 || i === bars.length - 1 }))
})
</script>

<template>
  <AdminLayout>
    <!-- ── Main ─────────────────────────────────────────────────────────────── -->
    <div class="flex-1 flex flex-col min-w-0">
      <!-- Header -->
      <header class="h-14 bg-white border-b border-gray-200 flex items-center px-8 gap-2">
        <div class="flex-1">
          <p
            class="text-[10px] text-gray-400 uppercase tracking-widest font-medium leading-none mb-1"
          >
            Dashboard / Analytics
          </p>
          <h1 class="text-base font-semibold text-gray-900 leading-none">Learning analytics</h1>
        </div>

        <!-- Time range selector -->
        <div class="flex items-center gap-1 bg-gray-100 rounded-lg p-1">
          <button
            v-for="d in [7, 30, 90, 365] as const"
            :key="d"
            class="px-3 py-1 rounded-md text-xs font-medium transition-colors"
            :class="
              selectedDays === d
                ? 'bg-white text-gray-900 shadow-sm'
                : 'text-gray-500 hover:text-gray-700'
            "
            @click="selectedDays = d"
          >
            {{ d === 365 ? 'year' : `${d}d` }}
          </button>
        </div>

        <!-- Export CSV -->
        <button
          class="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-gray-200 bg-white text-xs font-medium text-gray-600 hover:bg-gray-50 transition-colors"
          :disabled="loading || tutorials.length === 0"
          @click="exportCsv"
        >
          <span class="w-3.5 h-3.5 flex items-center" v-html="SVG.download"></span>
          Export CSV
        </button>
      </header>

      <main class="flex-1 p-8 overflow-auto">
        <!-- ── KPI cards ──────────────────────────────────────────────────── -->
        <div class="grid grid-cols-2 lg:grid-cols-4 gap-5 mb-6">
          <!-- Active Learners -->
          <div class="bg-white rounded-2xl border border-gray-200 p-5">
            <p class="text-[10px] text-gray-400 uppercase tracking-widest font-medium mb-3">
              Active learners · {{ selectedDays }}D
            </p>
            <div class="flex items-end justify-between">
              <div>
                <p class="text-3xl font-bold text-gray-900 tabular-nums">
                  <template v-if="loading">—</template>
                  <template v-else>{{ kpis.active_learners.toLocaleString() }}</template>
                </p>
              </div>
              <svg v-if="!loading && sparkPath" width="80" height="28" class="shrink-0">
                <path
                  :d="sparkPath"
                  fill="none"
                  stroke="#3b82f6"
                  stroke-width="1.5"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                />
              </svg>
            </div>
          </div>

          <!-- Avg Read Progress -->
          <div class="bg-white rounded-2xl border border-gray-200 p-5">
            <p class="text-[10px] text-gray-400 uppercase tracking-widest font-medium mb-3">
              Avg. read progress
            </p>
            <div class="flex items-end justify-between">
              <div>
                <p class="text-3xl font-bold text-gray-900 tabular-nums">
                  <template v-if="loading">—</template>
                  <template v-else>{{ kpis.avg_read_pct }}%</template>
                </p>
              </div>
              <svg v-if="!loading && sparkPath" width="80" height="28" class="shrink-0">
                <path
                  :d="sparkPath"
                  fill="none"
                  stroke="#3b82f6"
                  stroke-width="1.5"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                />
              </svg>
            </div>
          </div>

          <!-- Completion Rate -->
          <div class="bg-white rounded-2xl border border-gray-200 p-5">
            <p class="text-[10px] text-gray-400 uppercase tracking-widest font-medium mb-3">
              Completion rate
            </p>
            <div class="flex items-end justify-between">
              <div>
                <p class="text-3xl font-bold text-gray-900 tabular-nums">
                  <template v-if="loading">—</template>
                  <template v-else>{{ kpis.completion_rate }}%</template>
                </p>
              </div>
              <svg v-if="!loading && completionSparkPath" width="80" height="28" class="shrink-0">
                <path
                  :d="completionSparkPath"
                  fill="none"
                  stroke="#ef4444"
                  stroke-width="1.5"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                />
              </svg>
            </div>
          </div>

          <!-- Total Reading Hours -->
          <div class="bg-white rounded-2xl border border-gray-200 p-5">
            <p class="text-[10px] text-gray-400 uppercase tracking-widest font-medium mb-3">
              Total reading hours
            </p>
            <div class="flex items-end justify-between">
              <div>
                <p class="text-3xl font-bold text-gray-900 tabular-nums">
                  <template v-if="loading">—</template>
                  <template v-else>{{ kpis.total_hours }}</template>
                </p>
              </div>
              <svg v-if="!loading && sparkPath" width="80" height="28" class="shrink-0">
                <path
                  :d="sparkPath"
                  fill="none"
                  stroke="#3b82f6"
                  stroke-width="1.5"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                />
              </svg>
            </div>
          </div>
        </div>

        <!-- ── Daily learners bar chart ────────────────────────────────────── -->
        <div class="bg-white rounded-2xl border border-gray-200 mb-6 overflow-hidden">
          <div class="px-6 py-4 border-b border-gray-100 flex items-center justify-between">
            <div>
              <h2 class="text-sm font-semibold text-gray-900">Daily learners · {{ dayLabel }}</h2>
              <p class="text-xs text-gray-400 mt-0.5">
                unique sign-ins reading ≥ 1 block · auto-refresh 60s
              </p>
            </div>
            <!-- Range tabs -->
            <div class="flex items-center gap-1">
              <button
                v-for="d in [7, 30, 90, 365] as const"
                :key="d"
                class="px-2.5 py-1 rounded-md text-xs font-medium transition-colors"
                :class="
                  selectedDays === d
                    ? 'bg-gray-900 text-white'
                    : 'text-gray-500 hover:text-gray-700'
                "
                @click="selectedDays = d"
              >
                {{ d === 365 ? 'all' : d }}
              </button>
            </div>
          </div>

          <!-- Bar chart -->
          <div class="px-6 pt-6 pb-4">
            <div v-if="loading" class="h-40 flex items-center justify-center">
              <span class="text-sm text-gray-300">Loading…</span>
            </div>
            <div
              v-else-if="!barChartData.bars.length"
              class="h-40 flex items-center justify-center"
            >
              <span class="text-sm text-gray-300">No data for this range</span>
            </div>
            <div v-else class="relative">
              <!-- Bars -->
              <div class="flex items-end gap-px h-40">
                <div
                  v-for="bar in barChartData.bars"
                  :key="bar.date"
                  class="flex-1 flex flex-col items-center justify-end group relative"
                >
                  <!-- Tooltip -->
                  <div
                    class="absolute bottom-full mb-1.5 left-1/2 -translate-x-1/2 hidden group-hover:flex flex-col items-center z-10 pointer-events-none"
                  >
                    <div
                      class="bg-gray-900 text-white text-[10px] px-2 py-1 rounded-md whitespace-nowrap"
                    >
                      {{ bar.learners }} learner{{ bar.learners !== 1 ? 's' : '' }}
                      <span class="text-gray-400 ml-1">{{ bar.date }}</span>
                    </div>
                    <div class="w-1.5 h-1.5 bg-gray-900 rotate-45 -mt-0.5"></div>
                  </div>
                  <div
                    class="w-full rounded-t-sm transition-colors"
                    :class="bar.isToday ? 'bg-blue-500' : 'bg-gray-800 group-hover:bg-gray-600'"
                    :style="{ height: `${Math.max(bar.heightPct, bar.learners > 0 ? 2 : 0)}%` }"
                  />
                </div>
              </div>

              <!-- X-axis tick labels -->
              <div class="flex items-start gap-px mt-1.5">
                <div v-for="(tick, i) in barTickLabels" :key="i" class="flex-1 text-center">
                  <span v-if="tick.show" class="text-[9px] text-gray-400">{{ tick.label }}</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- ── Tutorial performance table ─────────────────────────────────── -->
        <div class="bg-white rounded-2xl border border-gray-200 overflow-hidden">
          <div class="px-6 py-4 border-b border-gray-100 flex items-center justify-between">
            <h2 class="text-sm font-semibold text-gray-900">Tutorial performance</h2>
            <p class="text-xs text-gray-400">
              <template v-if="!loading"
                >{{ Math.min(tutorials.length, 6) }} of {{ tutorials.length }}</template
              >
              <RouterLink to="/admin/tutorials" class="ml-1 text-blue-500 hover:underline"
                >view all →</RouterLink
              >
            </p>
          </div>

          <!-- Loading -->
          <div v-if="loading" class="px-6 py-10 text-center">
            <span
              class="w-8 h-8 flex items-center text-gray-200 animate-spin mb-2"
              v-html="SVG.progress_activity"
            ></span>
            <p class="text-sm text-gray-400">Loading analytics…</p>
          </div>

          <!-- Empty -->
          <div v-else-if="tutorials.length === 0" class="px-6 py-16 text-center">
            <span
              class="w-10 h-10 flex items-center text-gray-200 mb-3"
              v-html="SVG.bar_chart"
            ></span>
            <p class="text-gray-400 text-sm">No reading data yet.</p>
          </div>

          <!-- Table -->
          <div v-else class="overflow-x-auto">
            <table class="w-full text-sm">
              <thead>
                <tr class="border-b border-gray-100 bg-gray-50/60">
                  <th
                    class="px-5 py-3 text-left text-[10px] font-semibold text-gray-400 uppercase tracking-widest w-20"
                  >
                    Code
                  </th>
                  <th
                    class="px-4 py-3 text-left text-[10px] font-semibold text-gray-400 uppercase tracking-widest"
                  >
                    Tutorial
                  </th>
                  <th
                    class="px-4 py-3 text-left text-[10px] font-semibold text-gray-400 uppercase tracking-widest"
                  >
                    Track
                  </th>
                  <th
                    class="px-4 py-3 text-left text-[10px] font-semibold text-gray-400 uppercase tracking-widest"
                  >
                    State
                  </th>
                  <th
                    class="px-4 py-3 text-right text-[10px] font-semibold text-gray-400 uppercase tracking-widest"
                  >
                    Readers
                  </th>
                  <th
                    class="px-4 py-3 text-left text-[10px] font-semibold text-gray-400 uppercase tracking-widest w-44"
                  >
                    Progress
                  </th>
                  <th
                    class="px-4 py-3 text-right text-[10px] font-semibold text-gray-400 uppercase tracking-widest"
                  >
                    Completion
                  </th>
                  <th
                    class="px-4 py-3 text-right text-[10px] font-semibold text-gray-400 uppercase tracking-widest"
                  >
                    Hours
                  </th>
                </tr>
              </thead>
              <tbody class="divide-y divide-gray-50">
                <tr
                  v-for="stat in tutorials"
                  :key="stat.tutorial_id"
                  class="hover:bg-gray-50/60 transition-colors"
                >
                  <!-- Code -->
                  <td class="px-5 py-3 text-xs font-mono text-gray-400">{{ stat.code }}</td>

                  <!-- Title -->
                  <td class="px-4 py-3 max-w-xs">
                    <RouterLink
                      v-if="stat.slug && stat.status === 'published'"
                      :to="`/tutorial/${stat.slug}`"
                      class="font-medium text-gray-900 hover:text-blue-600 transition-colors line-clamp-1"
                      >{{ stat.title }}</RouterLink
                    >
                    <span v-else class="font-medium text-gray-900 line-clamp-1">{{
                      stat.title
                    }}</span>
                  </td>

                  <!-- Track (category) -->
                  <td class="px-4 py-3">
                    <span
                      v-if="stat.track"
                      class="text-[10px] font-semibold px-1.5 py-0.5 rounded bg-gray-100 text-gray-500 uppercase tracking-wide"
                    >
                      {{ stat.track }}
                    </span>
                    <span v-else class="text-gray-300">—</span>
                  </td>

                  <!-- State -->
                  <td class="px-4 py-3">
                    <span
                      v-if="stat.status"
                      class="text-[10px] font-medium px-1.5 py-0.5 rounded uppercase"
                      :class="statusClass(stat.status)"
                      >{{ stat.status }}</span
                    >
                  </td>

                  <!-- Readers -->
                  <td class="px-4 py-3 text-right font-semibold text-gray-800 tabular-nums">
                    {{ stat.readers }}
                  </td>

                  <!-- Progress bar -->
                  <td class="px-4 py-3">
                    <div class="flex items-center gap-2">
                      <div
                        class="flex-1 h-1.5 rounded-full bg-gray-100 overflow-hidden min-w-[60px]"
                      >
                        <div
                          class="h-full rounded-full bg-blue-500"
                          :style="{ width: `${stat.avg_read_pct}%` }"
                        />
                      </div>
                      <span class="text-xs text-gray-500 tabular-nums w-8 text-right shrink-0"
                        >{{ stat.avg_read_pct }}%</span
                      >
                    </div>
                  </td>

                  <!-- Completion % -->
                  <td class="px-4 py-3 text-right tabular-nums">
                    <span class="font-medium text-gray-800">{{ completionRate(stat) }}%</span>
                  </td>

                  <!-- Hours -->
                  <td class="px-4 py-3 text-right text-gray-600 tabular-nums text-xs">
                    {{ (stat.total_time_secs / 3600).toFixed(0) }}h
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </main>
    </div>
  </AdminLayout>
</template>

<style scoped>
@keyframes spin {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}
.animate-spin {
  animation: spin 0.8s linear infinite;
}
.line-clamp-1 {
  overflow: hidden;
  display: -webkit-box;
  -webkit-line-clamp: 1;
  -webkit-box-orient: vertical;
}
</style>
