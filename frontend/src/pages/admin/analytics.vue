<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["admin"] } }
</route>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { RouterLink } from 'vue-router'
import api from '@/composables/useApi'
import AdminLayout from '@/components/admin/AdminLayout.vue'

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
          <AppIcon icon="download-outline" size="14" />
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
            <AppIcon
              icon="progress-activity-outline"
              size="32"
              class="text-gray-200 animate-spin mb-2"
            />
            <p class="text-sm text-gray-400">Loading analytics…</p>
          </div>

          <!-- Empty -->
          <div v-else-if="tutorials.length === 0" class="px-6 py-16 text-center">
            <AppIcon icon="bar-chart-outline" size="40" class="text-gray-200 mb-3" />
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
