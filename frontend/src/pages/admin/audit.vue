<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["admin"] } }
</route>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { RouterLink } from 'vue-router'
import { allPages } from '@/utils/paging'
import AdminLayout from '@/components/admin/AdminLayout.vue'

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
  if (event === 'submitted') return 'send-outline'
  if (event === 'approved') return 'check-circle-outline'
  if (event === 'published') return 'public-outline'
  if (event === 'unpublished') return 'visibility-off-outline'
  if (event === 'transcode_ready') return 'video-file-outline'
  if (event === 'transcode_failed') return 'error-outline'
  return 'notifications-outline'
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
    entries.value = await allPages('/notifications/admin/audit', {}, 200)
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
            <AppIcon
              icon="search-outline"
              size="16"
              class="absolute left-2.5 top-1/2 -translate-y-1/2 text-gray-400"
            />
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
            <AppIcon icon="refresh-outline" size="14" />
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
            <AppIcon icon="manage-history-outline" size="48" class="text-gray-200 mb-4" />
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
                  <AppIcon :icon="eventIcon(entry.event)" size="17" />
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
