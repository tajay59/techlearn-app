<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["admin"] } }
</route>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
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
  search: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>`,
  refresh: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="23 4 23 10 17 10"/><polyline points="1 20 1 14 7 14"/><path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/></svg>`,
  send: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>`,
  check_circle: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>`,
  public: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>`,
  visibility_off: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/></svg>`,
  video_file: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><polygon points="10 11 8 13 10 15 16 12 10 11"/></svg>`,
  error: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>`,
  notifications: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg>`,
}

// ── Types ─────────────────────────────────────────────────────────────────────

interface AuditEntry {
  id: string
  user_id: string
  message: string
  event: string | null
  tutorial_id: string | null
  read: boolean
  created_at: string
}

// ── State ─────────────────────────────────────────────────────────────────────

const entries = ref<AuditEntry[]>([])
const loading = ref(true)
const eventFilter = ref<string>('all')
const search = ref('')

// ── Event types ───────────────────────────────────────────────────────────────

const EVENT_FILTERS = [
  { key: 'all', label: 'All events' },
  { key: 'submitted', label: 'Submitted' },
  { key: 'approved', label: 'Approved' },
  { key: 'published', label: 'Published' },
  { key: 'unpublished', label: 'Unpublished' },
  { key: 'transcode_ready', label: 'Asset ready' },
  { key: 'transcode_failed', label: 'Asset failed' },
]

// ── Helpers ───────────────────────────────────────────────────────────────────

function fmtTs(iso: string) {
  const d = new Date(iso)
  const now = new Date()
  const diff = now.getTime() - d.getTime()
  const mins = Math.floor(diff / 60000)
  if (mins < 1) return 'just now'
  if (mins < 60) return `${mins}m ago`
  if (mins < 1440) return `${Math.floor(mins / 60)}h ago`
  return d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })
}

function fmtFull(iso: string) {
  return new Date(iso).toLocaleString('en-GB', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  })
}

function eventIcon(event: string | null): string {
  if (event === 'submitted') return SVG.send
  if (event === 'approved') return SVG.check_circle
  if (event === 'published') return SVG.public
  if (event === 'unpublished') return SVG.visibility_off
  if (event === 'transcode_ready') return SVG.video_file
  if (event === 'transcode_failed') return SVG.error
  return SVG.notifications
}

function eventColor(event: string | null) {
  if (event === 'submitted') return 'text-blue-600 bg-blue-50'
  if (event === 'approved') return 'text-emerald-600 bg-emerald-50'
  if (event === 'published') return 'text-emerald-700 bg-emerald-100'
  if (event === 'unpublished') return 'text-amber-600 bg-amber-50'
  if (event === 'transcode_ready') return 'text-purple-600 bg-purple-50'
  if (event === 'transcode_failed') return 'text-red-600 bg-red-50'
  return 'text-gray-500 bg-gray-100'
}

function eventLabel(event: string | null) {
  if (!event) return 'system'
  return event.replace(/_/g, ' ')
}

const filtered = computed(() => {
  let list = entries.value
  if (eventFilter.value !== 'all') list = list.filter(e => e.event === eventFilter.value)
  const q = search.value.trim().toLowerCase()
  if (q) list = list.filter(e => e.message.toLowerCase().includes(q))
  return list
})

const counts = computed(() => {
  const map: Record<string, number> = { all: entries.value.length }
  for (const e of entries.value) {
    if (e.event) map[e.event] = (map[e.event] ?? 0) + 1
  }
  return map
})

// ── Data ──────────────────────────────────────────────────────────────────────

async function fetchAudit() {
  loading.value = true
  try {
    const res = await api.get('/notifications/admin/audit?limit=200')
    entries.value = Array.isArray(res.data) ? res.data : []
  } catch {
    entries.value = []
  } finally {
    loading.value = false
  }
}

onMounted(fetchAudit)
</script>

<template>
  <AdminLayout>
    <!-- ── Main ───────────────────────────────────────────────────────────────── -->
    <div class="flex-1 flex flex-col min-w-0">
      <!-- Header -->
      <header class="h-14 bg-white border-b border-gray-200 flex items-center px-8 gap-3">
        <div>
          <p class="text-[10px] font-semibold text-gray-400 tracking-wider">PEOPLE / AUDIT</p>
          <h1 class="text-sm font-bold text-gray-900 leading-tight">Audit log</h1>
        </div>
        <div class="ml-auto flex items-center gap-2">
          <div class="relative">
            <span
              class="w-4 h-4 flex items-center absolute left-2.5 top-1/2 -translate-y-1/2 text-gray-400"
              v-html="SVG.search"
            ></span>
            <input
              v-model="search"
              type="text"
              placeholder="Search messages…"
              class="pl-8 pr-3 py-1.5 text-xs rounded-lg border border-gray-200 bg-white text-gray-700 focus:outline-none focus:border-blue-400 w-52"
            />
          </div>
          <button
            class="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium border border-gray-200 text-gray-600 hover:bg-gray-50 transition-colors"
            @click="fetchAudit"
          >
            <span class="w-3.5 h-3.5 flex items-center" v-html="SVG.refresh"></span>
            Refresh
          </button>
        </div>
      </header>

      <main class="flex-1 flex flex-col min-h-0 overflow-hidden">
        <!-- Event type filter tabs -->
        <div
          class="px-8 pt-5 pb-0 flex items-center gap-1 border-b border-gray-200 bg-white overflow-x-auto"
        >
          <button
            v-for="f in EVENT_FILTERS"
            :key="f.key"
            class="flex items-center gap-1.5 px-3 py-2 text-xs font-medium border-b-2 transition-colors -mb-px whitespace-nowrap shrink-0"
            :class="
              eventFilter === f.key
                ? 'border-gray-900 text-gray-900'
                : 'border-transparent text-gray-500 hover:text-gray-700'
            "
            @click="eventFilter = f.key"
          >
            {{ f.label }}
            <span
              v-if="counts[f.key]"
              class="text-[10px] px-1.5 py-0.5 rounded-full font-semibold"
              :class="
                eventFilter === f.key ? 'bg-gray-900 text-white' : 'bg-gray-100 text-gray-500'
              "
              >{{ counts[f.key] }}</span
            >
          </button>
        </div>

        <!-- Log entries -->
        <div class="flex-1 overflow-y-auto px-8 py-5">
          <!-- Skeleton -->
          <div v-if="loading" class="space-y-2">
            <div
              v-for="n in 8"
              :key="n"
              class="h-12 bg-white rounded-xl border border-gray-200 animate-pulse"
            />
          </div>

          <!-- Empty -->
          <div
            v-else-if="filtered.length === 0"
            class="flex flex-col items-center justify-center py-20 text-center"
          >
            <span
              class="w-12 h-12 flex items-center text-gray-200 mb-4"
              v-html="SVG.manage_history"
            ></span>
            <p class="text-sm text-gray-400">
              {{ search ? 'No events match your search' : 'No events recorded yet' }}
            </p>
          </div>

          <!-- Timeline -->
          <div v-else class="relative">
            <!-- Vertical line -->
            <div class="absolute left-[22px] top-3 bottom-3 w-px bg-gray-200" />

            <div class="space-y-1">
              <div
                v-for="entry in filtered"
                :key="entry.id"
                class="relative flex items-start gap-4 py-2.5 group"
              >
                <!-- Icon bubble -->
                <div
                  class="relative z-10 w-11 h-11 rounded-full flex items-center justify-center shrink-0 border-2 border-white shadow-sm"
                  :class="eventColor(entry.event)"
                >
                  <span
                    class="w-[17px] h-[17px] flex items-center"
                    v-html="eventIcon(entry.event)"
                  ></span>
                </div>

                <!-- Content card -->
                <div
                  class="flex-1 bg-white border border-gray-100 rounded-xl px-4 py-3 hover:border-gray-200 transition-colors"
                >
                  <div class="flex items-start justify-between gap-3">
                    <div class="flex-1 min-w-0">
                      <!-- Event badge -->
                      <span
                        v-if="entry.event"
                        class="inline-block text-[10px] font-bold px-2 py-0.5 rounded-full uppercase tracking-wide mb-1"
                        :class="eventColor(entry.event)"
                        >{{ eventLabel(entry.event) }}</span
                      >

                      <!-- Message -->
                      <p class="text-xs text-gray-700 leading-relaxed">{{ entry.message }}</p>

                      <!-- Tutorial link -->
                      <div v-if="entry.tutorial_id" class="mt-1">
                        <RouterLink
                          :to="`/builder/${entry.tutorial_id}`"
                          class="text-[10px] text-blue-500 hover:underline font-mono"
                          >{{ entry.tutorial_id }}</RouterLink
                        >
                      </div>
                    </div>

                    <!-- Timestamp -->
                    <div class="shrink-0 text-right">
                      <p
                        class="text-[11px] text-gray-400 leading-none"
                        :title="fmtFull(entry.created_at)"
                      >
                        {{ fmtTs(entry.created_at) }}
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>
  </AdminLayout>
</template>

<style scoped>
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
