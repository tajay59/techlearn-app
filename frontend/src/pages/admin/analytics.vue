<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["admin"] } }
</route>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { RouterLink } from 'vue-router'
import api from '@/composables/useApi'
import AdminLayout from '@/components/admin/AdminLayout.vue'
import DataTable from '@/components/admin/DataTable.vue'
import StatRow from '@/components/admin/StatRow.vue'
import StatusChip from '@/components/shared/StatusChip.vue'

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

const numbers = computed(() => {
  const k = loading.value ? null : kpis.value
  return [
    {
      label: `Active learners · ${selectedDays.value}D`,
      value: k?.active_learners.toLocaleString(),
      spark: k ? dailySeries.value.map(d => d.learners) : [],
    },
    { label: 'Avg. read progress', value: k && `${k.avg_read_pct}%` },
    { label: 'Completion rate', value: k && `${k.completion_rate}%` },
    { label: 'Total reading hours', value: k?.total_hours },
  ]
})

// ── Bar chart ──────────────────────────────────────────────────────────────

const barChartData = computed(() => {
  const series = dailySeries.value
  if (!series.length) return { bars: [], maxVal: 1 }
  const maxVal = Math.max(...series.map(d => d.learners), 1)
  const bars = series.map(d => ({
    date: d.date,
    learners: d.learners,
    heightPct: (d.learners / maxVal) * 100,
  }))
  return { bars, maxVal }
})

// ── Helpers ────────────────────────────────────────────────────────────────

function completionRate(stat: TutorialStat): number {
  if (!stat.readers) return 0
  return Math.round((stat.completed_count / stat.readers) * 100)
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

// ── Bar chart labels ─────────────────────────────────────────────────────────

const shortDate = (iso: string) =>
  new Date(iso).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' })
const learnersText = (n: number) => `${n} learner${n !== 1 ? 's' : ''}`

/** The first day, the last, and two between them. */
const ticks = computed(() => {
  const bars = barChartData.value.bars
  if (bars.length < 4) return bars.map(b => shortDate(b.date))
  return [0, 1, 2, 3].map(i => shortDate(bars[Math.round((i / 3) * (bars.length - 1))].date))
})

/** The chart in words, for a screen reader. */
const chartText = computed(() => {
  const { bars, maxVal } = barChartData.value
  const best = bars.find(b => b.learners === maxVal)
  return `Daily learners, ${dayLabel.value}. ${best ? `Most: ${learnersText(maxVal)} on ${shortDate(best.date)}.` : 'None.'}`
})

const columns = [
  { key: 'code', label: 'Code', class: 'whitespace-nowrap', wide: true },
  { key: 'title', label: 'Tutorial', class: 'w-full max-w-0' },
  { key: 'track', label: 'Track', wide: true },
  { key: 'state', label: 'State' },
  { key: 'readers', label: 'Readers', class: 'sm:text-right' },
  { key: 'progress', label: 'Progress' },
  { key: 'completion', label: 'Completion', class: 'sm:text-right', wide: true },
  { key: 'hours', label: 'Hours', class: 'sm:text-right', wide: true },
]
</script>

<template>
  <AdminLayout title="Learning analytics">
    <template #actions>
      <div class="flex gap-1" role="group" aria-label="Period">
        <button
          v-for="d in [7, 30, 90, 365] as const"
          :key="d"
          type="button"
          class="pick"
          :aria-pressed="selectedDays === d"
          @click="selectedDays = d"
        >
          {{ d === 365 ? 'year' : `${d}d` }}
        </button>
      </div>
      <button
        type="button"
        class="btn"
        :disabled="loading || tutorials.length === 0"
        @click="exportCsv"
      >
        <AppIcon icon="download-outline" size="17" /> Export CSV
      </button>
    </template>

    <StatRow :items="numbers" />

    <section aria-labelledby="daily" class="mt-9">
      <h2 id="daily" class="display text-[17px] font-semibold">Daily learners · {{ dayLabel }}</h2>
      <p class="mb-3 mt-0.5 text-[13px] text-b-muted">
        unique sign-ins reading ≥ 1 block · auto-refresh 60s
      </p>
      <div class="panel px-4 pb-3 pt-5 sm:px-5" :aria-busy="loading || undefined">
        <div v-if="loading" class="skeleton h-48" />
        <p
          v-else-if="!barChartData.bars.length"
          class="grid h-48 place-items-center text-[14px] text-b-muted"
        >
          No data for this range
        </p>
        <div v-else role="img" :aria-label="chartText">
          <div class="grid grid-cols-[auto_minmax(0,1fr)] gap-x-3 font-mono text-[12px]">
            <!-- The scale: the highest day, and zero -->
            <div class="flex h-44 flex-col justify-between text-right leading-none text-b-muted">
              <span>{{ barChartData.maxVal }}</span><span>0</span>
            </div>
            <div
              class="flex h-44 items-end gap-px border-b border-t border-b-border2 border-t-b-border sm:gap-0.5"
            >
              <div
                v-for="(bar, i) in barChartData.bars"
                :key="bar.date"
                class="group relative flex h-full flex-1 items-end"
              >
                <div
                  class="w-full rounded-t-[2px] bg-brand group-hover:bg-brand/75"
                  :style="{ height: `${Math.max(bar.heightPct, bar.learners > 0 ? 2 : 0)}%` }"
                />
                <div
                  class="pointer-events-none absolute bottom-full z-10 mb-1 hidden whitespace-nowrap rounded-brand border border-b-border2 bg-b-card px-2.5 py-1.5 shadow-md group-hover:block"
                  :class="i < barChartData.bars.length / 2 ? 'left-0' : 'right-0'"
                >
                  <span class="font-medium text-b-ink">{{ learnersText(bar.learners) }}</span>
                  <span class="ml-2 text-b-muted">{{ shortDate(bar.date) }}</span>
                </div>
              </div>
            </div>
            <div class="col-start-2 mt-2 flex justify-between text-b-muted">
              <span v-for="tick in ticks" :key="tick">{{ tick }}</span>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section aria-labelledby="performance" class="mt-9">
      <div class="mb-3 flex items-baseline justify-between gap-4">
        <h2 id="performance" class="display text-[17px] font-semibold">
          Tutorial performance
          <span v-if="!loading" class="count ml-1">{{ tutorials.length }}</span>
        </h2>
        <RouterLink to="/admin/tutorials" class="link text-[13.5px]">view all →</RouterLink>
      </div>
      <DataTable
        label="Tutorial performance"
        :columns="columns"
        :rows="tutorials"
        row-key="tutorial_id"
        :loading="loading"
      >
        <template #empty>No reading data yet.</template>
        <template #cell-code="{ row }">
          <span class="font-mono text-[12px] text-b-muted">{{ row.code }}</span>
        </template>
        <template #cell-title="{ row }">
          <RouterLink
            v-if="row.slug && row.status === 'published'"
            :to="`/tutorial/${row.slug}`"
            class="link !block truncate !text-b-ink"
            >{{ row.title }}</RouterLink
          >
          <span v-else class="block truncate font-medium">{{ row.title }}</span>
        </template>
        <template #cell-track="{ row }">
          <span class="whitespace-nowrap text-b-ink2">{{ row.track ?? '—' }}</span>
        </template>
        <template #cell-state="{ row }">
          <StatusChip v-if="row.status" :status="row.status" />
        </template>
        <template #cell-readers="{ row }">
          <span class="count !text-b-ink">{{ row.readers }}</span><span
            class="text-b-muted sm:hidden"
          >
            readers</span
          >
        </template>
        <template #cell-progress="{ row }">
          <div class="flex w-36 items-center gap-2.5">
            <span
              class="h-1.5 flex-1 overflow-hidden rounded-full bg-b-surface2"
              aria-hidden="true"
            >
              <span
                class="block h-full rounded-full bg-brand"
                :style="{ width: `${row.avg_read_pct}%` }"
              />
            </span>
            <span class="count w-9 text-right">{{ row.avg_read_pct }}%</span>
          </div>
        </template>
        <template #cell-completion="{ row }">
          <span class="count !text-b-ink">{{ completionRate(row) }}%</span>
        </template>
        <template #cell-hours="{ row }">
          <span class="count">{{ (row.total_time_secs / 3600).toFixed(0) }}h</span>
        </template>
      </DataTable>
    </section>
  </AdminLayout>
</template>
