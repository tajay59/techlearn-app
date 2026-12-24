<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["editor", "admin"] } }
</route>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { RouterLink } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import api from '@/composables/useApi'
import { allPages } from '@/utils/paging'
import type { Track } from '@/types/tutorial'
import AdminLayout from '@/components/admin/AdminLayout.vue'
import { apiErrorMessage } from '@/utils/apiError'

const auth = useAuthStore()

// ── Types ─────────────────────────────────────────────────────────────────────

interface Tutorial {
  id: string
  slug: string
  title: string
  subtitle: string
  description: string
  category: string
  tags: string[]
  author_id: string
  status: 'draft' | 'in_review' | 'approved' | 'published' | 'archived'
  created_at: string
  updated_at: string
  published_at?: string | null
}

// ── State ─────────────────────────────────────────────────────────────────────

const tutorials = ref<Tutorial[]>([])
const loading = ref(true)
const statusFilter = ref<string>('all')
const search = ref('')
const actioning = ref<string | null>(null)
const toast = ref<{ msg: string; type: 'ok' | 'err' } | null>(null)

const deleteConfirm = ref<string | null>(null)

// ── Tab ───────────────────────────────────────────────────────────────────────

const activeTab = ref<'tutorials' | 'tracks' | 'locks'>('tutorials')

// ── Tracks state ──────────────────────────────────────────────────────────────

const tracks = ref<Track[]>([])
const tracksLoading = ref(false)
const trackDialog = ref(false)
const trackSaving = ref(false)
const trackDeleteId = ref<string | null>(null)
const trackForm = ref({ name: '', slug: '', color: '#1f8a5b', description: '', order: 0 })
const editingTrackId = ref<string | null>(null)

function openNewTrack() {
  editingTrackId.value = null
  trackForm.value = {
    name: '',
    slug: '',
    color: '#1f8a5b',
    description: '',
    order: tracks.value.length + 1,
  }
  trackDialog.value = true
}

function openEditTrack(t: Track) {
  editingTrackId.value = t.id
  trackForm.value = {
    name: t.name,
    slug: t.slug,
    color: t.color,
    description: t.description,
    order: t.order,
  }
  trackDialog.value = true
}

function autoSlug() {
  if (!editingTrackId.value) {
    trackForm.value.slug = trackForm.value.name
      .toLowerCase()
      .trim()
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/(^-|-$)/g, '')
  }
}

async function fetchTracks() {
  tracksLoading.value = true
  try {
    const res = await api.get<Track[]>('/tracks')
    tracks.value = res.data
  } catch {
    showToast('Could not load tracks', 'err')
  } finally {
    tracksLoading.value = false
  }
}

async function saveTrack() {
  trackSaving.value = true
  try {
    if (editingTrackId.value) {
      await api.put(`/tracks/${editingTrackId.value}`, trackForm.value)
    } else {
      await api.post('/tracks', trackForm.value)
    }
    trackDialog.value = false
    await fetchTracks()
    showToast(editingTrackId.value ? 'Track updated' : 'Track created', 'ok')
  } catch (err: any) {
    showToast(apiErrorMessage(err) ?? 'Save failed', 'err')
  } finally {
    trackSaving.value = false
  }
}

async function deleteTrack() {
  const id = trackDeleteId.value
  if (!id) return
  try {
    await api.delete(`/tracks/${id}`)
    trackDeleteId.value = null
    await fetchTracks()
    showToast('Track deleted', 'ok')
  } catch (err: any) {
    showToast(apiErrorMessage(err) ?? 'Delete failed', 'err')
  }
}

// ── Locks state ───────────────────────────────────────────────────────────────

interface LockEntry {
  tutorial_id: string
  locked_by_id: string
  locked_by_name: string
  since: string
}

const locks = ref<LockEntry[]>([])
const locksLoading = ref(false)
const releasing = ref<string | null>(null)

async function fetchLocks() {
  locksLoading.value = true
  try {
    const res = await api.get<LockEntry[]>('/tutorials/admin/locks')
    locks.value = Array.isArray(res.data) ? res.data : []
  } catch {
    showToast('Could not load locks', 'err')
  } finally {
    locksLoading.value = false
  }
}

async function forceRelease(tutorialId: string) {
  releasing.value = tutorialId
  try {
    await api.delete(`/tutorials/admin/locks/${tutorialId}`)
    await fetchLocks()
    showToast('Lock released', 'ok')
  } catch (err: any) {
    showToast(apiErrorMessage(err) ?? 'Release failed', 'err')
  } finally {
    releasing.value = null
  }
}

function switchToLocks() {
  activeTab.value = 'locks'
  fetchLocks()
}

// ── Helpers ───────────────────────────────────────────────────────────────────

function showToast(msg: string, type: 'ok' | 'err') {
  toast.value = { msg, type }
  setTimeout(() => {
    toast.value = null
  }, 3500)
}

function fmtDate(iso: string) {
  return new Date(iso).toLocaleDateString('en-GB', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  })
}

function fmtRelative(iso: string) {
  const diff = Date.now() - new Date(iso).getTime()
  const days = Math.floor(diff / 86400000)
  if (days === 0) return 'today'
  if (days === 1) return 'yesterday'
  if (days < 30) return `${days}d ago`
  return fmtDate(iso)
}

const STATUS_FILTERS = [
  { key: 'all', label: 'All' },
  { key: 'draft', label: 'Draft' },
  { key: 'in_review', label: 'In review' },
  { key: 'approved', label: 'Approved' },
  { key: 'published', label: 'Published' },
  { key: 'archived', label: 'Archived' },
]

const filtered = computed(() => {
  let list = tutorials.value
  if (statusFilter.value !== 'all') list = list.filter(t => t.status === statusFilter.value)
  const q = search.value.trim().toLowerCase()
  if (q)
    list = list.filter(
      t =>
        t.title.toLowerCase().includes(q) ||
        t.category.toLowerCase().includes(q) ||
        t.tags.some(tag => tag.toLowerCase().includes(q)),
    )
  return list
})

const counts = computed(() => {
  const map: Record<string, number> = { all: tutorials.value.length }
  for (const t of tutorials.value) {
    map[t.status] = (map[t.status] ?? 0) + 1
  }
  return map
})

function statusClasses(s: string) {
  if (s === 'published') return 'bg-emerald-50 text-emerald-700 border-emerald-200'
  if (s === 'in_review') return 'bg-amber-50 text-amber-700 border-amber-200'
  if (s === 'approved') return 'bg-blue-50 text-blue-700 border-blue-200'
  if (s === 'archived') return 'bg-gray-100 text-gray-500 border-gray-200'
  return 'bg-gray-50 text-gray-600 border-gray-200'
}

function statusLabel(s: string) {
  if (s === 'in_review') return 'In review'
  return s.charAt(0).toUpperCase() + s.slice(1)
}

const ACTION_DONE: Record<string, string> = {
  approve: 'Tutorial approved',
  'request-changes': 'Sent back to the author',
  publish: 'Tutorial published',
  unpublish: 'Tutorial unpublished',
  archive: 'Tutorial archived',
}

// Actions available per status + role
function availableActions(t: Tutorial): { label: string; action: string; danger?: boolean }[] {
  const role = auth.role ?? ''
  const s = t.status
  const actions: { label: string; action: string; danger?: boolean }[] = []

  if (s === 'in_review' && (role === 'editor' || role === 'admin')) {
    actions.push({ label: 'Approve', action: 'approve' })
    actions.push({ label: 'Request changes', action: 'request-changes' })
  }
  if (s === 'approved' && role === 'admin') actions.push({ label: 'Publish', action: 'publish' })
  if (s === 'published' && role === 'admin')
    actions.push({ label: 'Unpublish', action: 'unpublish' })
  if (s !== 'archived' && role === 'admin')
    actions.push({ label: 'Archive', action: 'archive', danger: true })
  // Deleting is for good, so it takes two steps: only what is archived can go.
  if (s === 'archived' && role === 'admin')
    actions.push({ label: 'Delete', action: 'delete', danger: true })

  return actions
}

// ── Data ──────────────────────────────────────────────────────────────────────

async function fetchTutorials() {
  loading.value = true
  try {
    tutorials.value = await allPages<Tutorial>('/tutorials')
  } catch {
    showToast('Could not load tutorials', 'err')
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  fetchTutorials()
  fetchTracks()
})

async function doAction(t: Tutorial, action: string) {
  if (action === 'delete') {
    deleteConfirm.value = t.id
    return
  }
  actioning.value = `${t.id}:${action}`
  try {
    await api.post(`/tutorials/${t.id}/${action}`)
    await fetchTutorials()
    showToast(ACTION_DONE[action] ?? 'Done', 'ok')
  } catch (err: any) {
    showToast(apiErrorMessage(err) ?? `${action} failed`, 'err')
  } finally {
    actioning.value = null
  }
}

async function confirmDelete() {
  const id = deleteConfirm.value
  if (!id) return
  try {
    await api.delete(`/tutorials/${id}`)
    deleteConfirm.value = null
    await fetchTutorials()
    showToast('Tutorial deleted', 'ok')
  } catch (err: any) {
    showToast(apiErrorMessage(err) ?? 'Delete failed', 'err')
  }
}
</script>

<template>
  <AdminLayout>
    <!-- ── Main ───────────────────────────────────────────────────────────────── -->
    <div class="flex-1 flex flex-col min-w-0">
      <!-- Header -->
      <header class="h-14 bg-white border-b border-gray-200 flex items-center px-8 gap-3">
        <div>
          <p class="text-[10px] font-semibold text-gray-400 tracking-wider">CONTENT / TUTORIALS</p>
          <h1 class="text-sm font-bold text-gray-900 leading-tight">Tutorial management</h1>
        </div>
        <div class="ml-auto flex items-center gap-2">
          <template v-if="activeTab === 'tutorials'">
            <div class="relative">
              <AppIcon
                icon="search-outline"
                size="16"
                class="absolute left-2.5 top-1/2 -translate-y-1/2 text-gray-400"
              />
              <input
                v-model="search"
                type="text"
                placeholder="Search…"
                class="pl-8 pr-3 py-1.5 text-xs rounded-lg border border-gray-200 bg-white text-gray-700 focus:outline-none focus:border-blue-400 w-48"
              />
            </div>
            <RouterLink
              to="/builder/new"
              class="flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold bg-blue-600 text-white hover:bg-blue-700 transition-colors"
            >
              <AppIcon icon="add-outline" size="16" />
              New tutorial
            </RouterLink>
          </template>
          <template v-else-if="activeTab === 'tracks'">
            <button
              v-if="auth.role === 'admin' || auth.role === 'editor'"
              class="flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold bg-blue-600 text-white hover:bg-blue-700 transition-colors"
              @click="openNewTrack"
            >
              <AppIcon icon="add-outline" size="16" />
              New track
            </button>
          </template>
        </div>
      </header>

      <!-- Toast -->
      <Transition name="fade">
        <div
          v-if="toast"
          class="mx-8 mt-4 flex items-center gap-2 px-4 py-2.5 rounded-lg text-xs font-medium border"
          :class="
            toast.type === 'ok'
              ? 'bg-green-50 text-green-800 border-green-200'
              : 'bg-red-50 text-red-800 border-red-200'
          "
        >
          <AppIcon
            :icon="toast.type === 'ok' ? 'check-circle-outline' : 'error-outline'"
            size="16"
          />
          {{ toast.msg }}
        </div>
      </Transition>

      <main class="flex-1 flex flex-col min-h-0 overflow-hidden">
        <!-- Top-level tabs: Tutorials | Tracks -->
        <div class="px-8 pt-0 pb-0 flex items-center gap-0 border-b border-gray-200 bg-white">
          <button
            class="flex items-center gap-1.5 px-4 py-3 text-xs font-medium border-b-2 transition-colors -mb-px"
            :class="
              activeTab === 'tutorials'
                ? 'border-gray-900 text-gray-900'
                : 'border-transparent text-gray-500 hover:text-gray-700'
            "
            @click="activeTab = 'tutorials'"
          >
            <AppIcon icon="article-outline" size="14" />
            Tutorials
            <span
              class="text-[10px] px-1.5 py-0.5 rounded-full font-semibold"
              :class="
                activeTab === 'tutorials' ? 'bg-gray-900 text-white' : 'bg-gray-100 text-gray-500'
              "
            >
              {{ tutorials.length }}
            </span>
          </button>
          <button
            class="flex items-center gap-1.5 px-4 py-3 text-xs font-medium border-b-2 transition-colors -mb-px"
            :class="
              activeTab === 'tracks'
                ? 'border-gray-900 text-gray-900'
                : 'border-transparent text-gray-500 hover:text-gray-700'
            "
            @click="activeTab = 'tracks'"
          >
            <AppIcon icon="route-outline" size="14" />
            Tracks
            <span
              class="text-[10px] px-1.5 py-0.5 rounded-full font-semibold"
              :class="
                activeTab === 'tracks' ? 'bg-gray-900 text-white' : 'bg-gray-100 text-gray-500'
              "
            >
              {{ tracks.length }}
            </span>
          </button>
          <button
            v-if="auth.role === 'admin'"
            class="flex items-center gap-1.5 px-4 py-3 text-xs font-medium border-b-2 transition-colors -mb-px"
            :class="
              activeTab === 'locks'
                ? 'border-amber-500 text-amber-700'
                : 'border-transparent text-gray-500 hover:text-gray-700'
            "
            @click="switchToLocks"
          >
            <AppIcon icon="lock-outline" size="14" />
            Locks
            <span
              v-if="locks.length"
              class="text-[10px] px-1.5 py-0.5 rounded-full font-semibold bg-amber-100 text-amber-700"
            >
              {{ locks.length }}
            </span>
          </button>
          <!-- Status sub-tabs only visible in Tutorials tab -->
          <template v-if="activeTab === 'tutorials'">
            <div class="w-px h-5 bg-gray-200 mx-2" />
            <button
              v-for="f in STATUS_FILTERS"
              :key="f.key"
              class="flex items-center gap-1.5 px-3 py-3 text-xs font-medium border-b-2 transition-colors -mb-px"
              :class="
                statusFilter === f.key
                  ? 'border-blue-600 text-blue-700'
                  : 'border-transparent text-gray-500 hover:text-gray-700'
              "
              @click="statusFilter = f.key"
            >
              {{ f.label }}
              <span
                v-if="counts[f.key]"
                class="text-[10px] px-1.5 py-0.5 rounded-full font-semibold"
                :class="
                  statusFilter === f.key ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-500'
                "
                >{{ counts[f.key] }}</span
              >
            </button>
          </template>
        </div>

        <!-- ── TUTORIALS PANEL ─────────────────────────────────────────────────── -->
        <div v-if="activeTab === 'tutorials'" class="flex-1 overflow-y-auto px-8 py-5">
          <div v-if="loading" class="space-y-2">
            <div
              v-for="n in 6"
              :key="n"
              class="h-14 bg-white rounded-xl border border-gray-200 animate-pulse"
            />
          </div>

          <div
            v-else-if="filtered.length === 0"
            class="flex flex-col items-center justify-center py-20 text-center"
          >
            <AppIcon icon="article-outline" size="48" class="text-gray-200 mb-4" />
            <p class="text-sm text-gray-400">
              {{ search ? 'No tutorials match your search' : 'No tutorials in this status' }}
            </p>
            <RouterLink
              v-if="statusFilter === 'all' && !search"
              to="/builder/new"
              class="mt-4 text-xs text-blue-600 hover:underline"
              >Create the first tutorial</RouterLink
            >
          </div>

          <div v-else class="bg-white rounded-xl border border-gray-200 overflow-hidden">
            <table class="w-full text-left">
              <thead>
                <tr class="border-b border-gray-100 bg-gray-50">
                  <th
                    class="px-5 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider"
                  >
                    Title
                  </th>
                  <th
                    class="px-4 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider"
                  >
                    Category
                  </th>
                  <th
                    class="px-4 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider"
                  >
                    Status
                  </th>
                  <th
                    class="px-4 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider"
                  >
                    Updated
                  </th>
                  <th
                    class="px-4 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider"
                  ></th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="t in filtered"
                  :key="t.id"
                  class="border-b border-gray-50 hover:bg-gray-50 transition-colors group"
                >
                  <td class="px-5 py-3 max-w-xs">
                    <p class="text-xs font-semibold text-gray-900 truncate">{{ t.title }}</p>
                    <p v-if="t.description" class="text-[11px] text-gray-400 truncate mt-0.5">
                      {{ t.description }}
                    </p>
                  </td>
                  <td class="px-4 py-3">
                    <span
                      v-if="t.category"
                      class="text-[10px] font-medium px-2 py-0.5 rounded-full bg-blue-50 text-blue-700"
                      >{{ t.category }}</span
                    >
                    <span v-else class="text-[11px] text-gray-300">—</span>
                  </td>
                  <td class="px-4 py-3">
                    <span
                      class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold border"
                      :class="statusClasses(t.status)"
                    >
                      {{ statusLabel(t.status) }}
                    </span>
                  </td>
                  <td class="px-4 py-3">
                    <p class="text-[11px] text-gray-500">{{ fmtRelative(t.updated_at) }}</p>
                    <p v-if="t.published_at" class="text-[10px] text-emerald-600 mt-0.5">
                      Published {{ fmtDate(t.published_at) }}
                    </p>
                  </td>
                  <td class="px-4 py-3">
                    <div
                      class="flex items-center justify-end gap-1 opacity-0 group-hover:opacity-100 transition-opacity"
                    >
                      <RouterLink
                        :to="`/builder/${t.id}`"
                        class="p-1.5 rounded-lg text-gray-400 hover:text-blue-600 hover:bg-blue-50 transition-colors"
                        title="Open in builder"
                      >
                        <AppIcon icon="edit-outline" size="16" />
                      </RouterLink>
                      <RouterLink
                        v-if="t.status === 'in_review' || t.status === 'approved'"
                        :to="`/review/${t.id}`"
                        class="px-2.5 py-1.5 rounded-lg text-[11px] font-medium text-blue-700 border border-blue-200 hover:bg-blue-50 transition-colors"
                        title="See the version under review"
                      >
                        Review
                      </RouterLink>
                      <RouterLink
                        v-if="t.status === 'published'"
                        :to="`/tutorial/${t.slug}`"
                        target="_blank"
                        class="p-1.5 rounded-lg text-gray-400 hover:text-gray-700 hover:bg-gray-100 transition-colors"
                        title="View live"
                      >
                        <AppIcon icon="open-in-new-outline" size="16" />
                      </RouterLink>
                      <template v-for="act in availableActions(t)" :key="act.action">
                        <button
                          :disabled="actioning === `${t.id}:${act.action}`"
                          class="flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-[11px] font-medium transition-colors disabled:opacity-50"
                          :class="
                            act.danger
                              ? 'text-red-600 hover:bg-red-50 border border-red-100'
                              : 'text-gray-600 hover:bg-gray-100 border border-gray-200'
                          "
                          @click="doAction(t, act.action)"
                        >
                          <AppIcon
                            icon="progress-activity-outline"
                            size="12"
                            v-if="actioning === `${t.id}:${act.action}`"
                            class="animate-spin"
                          />
                          {{ actioning === `${t.id}:${act.action}` ? '…' : act.label }}
                        </button>
                      </template>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <!-- ── LOCKS PANEL ─────────────────────────────────────────────────────── -->
        <div v-else-if="activeTab === 'locks'" class="flex-1 overflow-y-auto px-8 py-5">
          <div class="flex items-center justify-between mb-4">
            <p class="text-xs text-gray-500">
              Active builder locks. Force-releasing a lock lets another user open the tutorial for
              editing.
            </p>
            <button
              class="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium text-gray-600 border border-gray-200 hover:bg-gray-50 transition-colors"
              @click="fetchLocks"
            >
              <AppIcon
                icon="refresh-outline"
                size="14"
                :class="locksLoading ? 'animate-spin' : ''"
              />
              Refresh
            </button>
          </div>

          <div v-if="locksLoading" class="space-y-2">
            <div
              v-for="n in 3"
              :key="n"
              class="h-16 bg-white rounded-xl border border-gray-200 animate-pulse"
            />
          </div>

          <div
            v-else-if="locks.length === 0"
            class="flex flex-col items-center justify-center py-20 text-center"
          >
            <AppIcon icon="lock-open-right-outline" size="48" class="text-gray-200 mb-4" />
            <p class="text-sm text-gray-400">No active locks — all tutorials are free to edit.</p>
          </div>

          <div v-else class="bg-white rounded-xl border border-gray-200 overflow-hidden">
            <table class="w-full text-left">
              <thead>
                <tr class="border-b border-gray-100 bg-gray-50">
                  <th
                    class="px-5 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider"
                  >
                    Tutorial ID
                  </th>
                  <th
                    class="px-4 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider"
                  >
                    Locked by
                  </th>
                  <th
                    class="px-4 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider"
                  >
                    Since
                  </th>
                  <th
                    class="px-4 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider"
                  >
                    Expires
                  </th>
                  <th class="px-4 py-3"></th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="lk in locks"
                  :key="lk.tutorial_id"
                  class="border-b border-gray-50 hover:bg-gray-50 transition-colors"
                >
                  <td class="px-5 py-3">
                    <RouterLink
                      :to="`/builder/${lk.tutorial_id}`"
                      class="font-mono text-[11px] text-blue-600 hover:underline"
                      >{{ lk.tutorial_id }}</RouterLink
                    >
                  </td>
                  <td class="px-4 py-3">
                    <p class="text-xs font-medium text-gray-900">{{ lk.locked_by_name }}</p>
                    <p class="text-[10px] text-gray-400 font-mono">{{ lk.locked_by_id }}</p>
                  </td>
                  <td class="px-4 py-3 text-xs text-gray-600">
                    {{
                      new Date(lk.since).toLocaleString('en-GB', {
                        hour: '2-digit',
                        minute: '2-digit',
                        day: 'numeric',
                        month: 'short',
                      })
                    }}
                  </td>
                  <td class="px-4 py-3 text-xs text-gray-400">
                    {{
                      new Date(new Date(lk.since).getTime() + 30 * 60 * 1000).toLocaleTimeString(
                        'en-GB',
                        { hour: '2-digit', minute: '2-digit' },
                      )
                    }}
                  </td>
                  <td class="px-4 py-3 text-right">
                    <button
                      :disabled="releasing === lk.tutorial_id"
                      class="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold text-amber-700 border border-amber-200 hover:bg-amber-50 transition-colors disabled:opacity-50 ml-auto"
                      @click="forceRelease(lk.tutorial_id)"
                    >
                      <AppIcon
                        icon="progress-activity-outline"
                        size="14"
                        v-if="releasing === lk.tutorial_id"
                        class="animate-spin"
                      />
                      <AppIcon icon="lock-open-right-outline" size="14" v-else />
                      Force release
                    </button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <!-- ── TRACKS PANEL ────────────────────────────────────────────────────── -->
        <div v-else class="flex-1 overflow-y-auto px-8 py-5">
          <div v-if="tracksLoading" class="space-y-2">
            <div
              v-for="n in 6"
              :key="n"
              class="h-16 bg-white rounded-xl border border-gray-200 animate-pulse"
            />
          </div>

          <div
            v-else-if="tracks.length === 0"
            class="flex flex-col items-center justify-center py-20 text-center"
          >
            <AppIcon icon="route-outline" size="48" class="text-gray-200 mb-4" />
            <p class="text-sm text-gray-400 mb-4">
              No tracks yet. Tracks organise tutorials into learning paths.
            </p>
            <button
              v-if="auth.role === 'admin' || auth.role === 'editor'"
              class="flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold bg-blue-600 text-white hover:bg-blue-700 transition-colors"
              @click="openNewTrack"
            >
              <AppIcon icon="add-outline" size="16" />
              Create first track
            </button>
          </div>

          <div v-else class="bg-white rounded-xl border border-gray-200 overflow-hidden">
            <table class="w-full text-left">
              <thead>
                <tr class="border-b border-gray-100 bg-gray-50">
                  <th
                    class="px-5 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider w-8"
                  ></th>
                  <th
                    class="px-4 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider"
                  >
                    Name
                  </th>
                  <th
                    class="px-4 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider"
                  >
                    Slug
                  </th>
                  <th
                    class="px-4 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider"
                  >
                    Description
                  </th>
                  <th
                    class="px-4 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider text-right"
                  >
                    Tutorials
                  </th>
                  <th
                    class="px-4 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider"
                  ></th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="tr in tracks"
                  :key="tr.id"
                  class="border-b border-gray-50 hover:bg-gray-50 transition-colors group"
                >
                  <!-- Colour swatch -->
                  <td class="px-5 py-3">
                    <span
                      class="inline-block w-3 h-3 rounded-full"
                      :style="{ background: tr.color }"
                    />
                  </td>
                  <!-- Name -->
                  <td class="px-4 py-3">
                    <p class="text-xs font-semibold text-gray-900">{{ tr.name }}</p>
                  </td>
                  <!-- Slug -->
                  <td class="px-4 py-3">
                    <code class="text-[11px] text-gray-500 font-mono">{{ tr.slug }}</code>
                  </td>
                  <!-- Description -->
                  <td class="px-4 py-3 max-w-xs">
                    <p class="text-[11px] text-gray-500 truncate">{{ tr.description || '—' }}</p>
                  </td>
                  <!-- Tutorial count -->
                  <td class="px-4 py-3 text-right">
                    <span class="text-xs font-semibold text-gray-700">{{ tr.tutorial_count }}</span>
                  </td>
                  <!-- Actions -->
                  <td class="px-4 py-3">
                    <div
                      class="flex items-center justify-end gap-1 opacity-0 group-hover:opacity-100 transition-opacity"
                    >
                      <button
                        v-if="auth.role === 'admin' || auth.role === 'editor'"
                        class="p-1.5 rounded-lg text-gray-400 hover:text-blue-600 hover:bg-blue-50 transition-colors"
                        title="Edit track"
                        @click="openEditTrack(tr)"
                      >
                        <AppIcon icon="edit-outline" size="16" />
                      </button>
                      <button
                        v-if="auth.role === 'admin'"
                        class="p-1.5 rounded-lg text-gray-400 hover:text-red-600 hover:bg-red-50 transition-colors"
                        title="Delete track"
                        @click="trackDeleteId = tr.id"
                      >
                        <AppIcon icon="delete-outline" size="16" />
                      </button>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </main>
    </div>

    <!-- ── Tutorial delete confirm ──────────────────────────────────────────── -->
    <Transition name="modal">
      <div v-if="deleteConfirm" class="fixed inset-0 z-50 flex items-center justify-center">
        <div class="absolute inset-0 bg-black/40" @click="deleteConfirm = null" />
        <div class="relative z-10 bg-white rounded-2xl shadow-2xl w-full max-w-sm mx-4 p-6">
          <h3 class="font-semibold text-gray-900 mb-2 text-sm">Delete tutorial?</h3>
          <p class="text-xs text-gray-500 mb-6">
            The tutorial goes for good, with all its versions, readers’ progress and the
            notifications about it. The audit log keeps its title and who deleted it.
          </p>
          <div class="flex justify-end gap-3">
            <button
              class="px-4 py-2 rounded-lg text-xs text-gray-600 hover:bg-gray-100 transition-colors"
              @click="deleteConfirm = null"
            >
              Cancel
            </button>
            <button
              class="px-4 py-2 rounded-lg text-xs font-semibold bg-red-600 text-white hover:bg-red-700 transition-colors"
              @click="confirmDelete"
            >
              Delete permanently
            </button>
          </div>
        </div>
      </div>
    </Transition>

    <!-- ── Track create / edit dialog ────────────────────────────────────────── -->
    <Transition name="modal">
      <div v-if="trackDialog" class="fixed inset-0 z-50 flex items-center justify-center">
        <div class="absolute inset-0 bg-black/40" @click="trackDialog = false" />
        <div class="relative z-10 bg-white rounded-2xl shadow-2xl w-full max-w-md mx-4 p-6">
          <h3 class="font-semibold text-gray-900 mb-5 text-sm">
            {{ editingTrackId ? 'Edit track' : 'New track' }}
          </h3>

          <div class="space-y-4">
            <!-- Name -->
            <div>
              <label
                class="block text-[10px] font-semibold text-gray-500 uppercase tracking-wider mb-1"
                >Name</label
              >
              <input
                v-model="trackForm.name"
                type="text"
                placeholder="e.g. Vue"
                class="w-full px-3 py-2 text-sm rounded-lg border border-gray-200 focus:outline-none focus:border-blue-400"
                @input="autoSlug"
              />
            </div>

            <!-- Slug -->
            <div>
              <label
                class="block text-[10px] font-semibold text-gray-500 uppercase tracking-wider mb-1"
                >Slug</label
              >
              <input
                v-model="trackForm.slug"
                type="text"
                placeholder="e.g. vue"
                class="w-full px-3 py-2 text-sm rounded-lg border border-gray-200 focus:outline-none focus:border-blue-400 font-mono"
              />
              <p class="text-[10px] text-gray-400 mt-1">
                Unique identifier used in URLs. Auto-generated from name on create.
              </p>
            </div>

            <!-- Colour + Order row -->
            <div class="flex gap-4">
              <div class="flex-1">
                <label
                  class="block text-[10px] font-semibold text-gray-500 uppercase tracking-wider mb-1"
                  >Colour</label
                >
                <div class="flex items-center gap-2">
                  <input
                    v-model="trackForm.color"
                    type="color"
                    class="w-9 h-9 rounded-lg border border-gray-200 cursor-pointer p-0.5"
                  />
                  <input
                    v-model="trackForm.color"
                    type="text"
                    placeholder="#1f8a5b"
                    class="flex-1 px-3 py-2 text-sm rounded-lg border border-gray-200 focus:outline-none focus:border-blue-400 font-mono"
                  />
                </div>
              </div>
              <div class="w-24">
                <label
                  class="block text-[10px] font-semibold text-gray-500 uppercase tracking-wider mb-1"
                  >Order</label
                >
                <input
                  v-model.number="trackForm.order"
                  type="number"
                  min="0"
                  class="w-full px-3 py-2 text-sm rounded-lg border border-gray-200 focus:outline-none focus:border-blue-400"
                />
              </div>
            </div>

            <!-- Description -->
            <div>
              <label
                class="block text-[10px] font-semibold text-gray-500 uppercase tracking-wider mb-1"
                >Description</label
              >
              <textarea
                v-model="trackForm.description"
                rows="3"
                placeholder="Short description shown on the homepage tracks grid…"
                class="w-full px-3 py-2 text-sm rounded-lg border border-gray-200 focus:outline-none focus:border-blue-400 resize-none"
              />
            </div>
          </div>

          <div class="flex justify-end gap-3 mt-6">
            <button
              class="px-4 py-2 rounded-lg text-xs text-gray-600 hover:bg-gray-100 transition-colors"
              @click="trackDialog = false"
            >
              Cancel
            </button>
            <button
              :disabled="trackSaving || !trackForm.name.trim() || !trackForm.slug.trim()"
              class="flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs font-semibold bg-blue-600 text-white hover:bg-blue-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              @click="saveTrack"
            >
              <AppIcon
                icon="progress-activity-outline"
                size="14"
                v-if="trackSaving"
                class="animate-spin"
              />
              {{ trackSaving ? 'Saving…' : editingTrackId ? 'Save changes' : 'Create track' }}
            </button>
          </div>
        </div>
      </div>
    </Transition>

    <!-- ── Track delete confirm ───────────────────────────────────────────────── -->
    <Transition name="modal">
      <div v-if="trackDeleteId" class="fixed inset-0 z-50 flex items-center justify-center">
        <div class="absolute inset-0 bg-black/40" @click="trackDeleteId = null" />
        <div class="relative z-10 bg-white rounded-2xl shadow-2xl w-full max-w-sm mx-4 p-6">
          <h3 class="font-semibold text-gray-900 mb-2 text-sm">Delete track?</h3>
          <p class="text-xs text-gray-500 mb-6">
            Removing this track will not delete its tutorials, but they will no longer appear under
            this learning path on the homepage. This cannot be undone.
          </p>
          <div class="flex justify-end gap-3">
            <button
              class="px-4 py-2 rounded-lg text-xs text-gray-600 hover:bg-gray-100 transition-colors"
              @click="trackDeleteId = null"
            >
              Cancel
            </button>
            <button
              class="px-4 py-2 rounded-lg text-xs font-semibold bg-red-600 text-white hover:bg-red-700 transition-colors"
              @click="deleteTrack"
            >
              Delete track
            </button>
          </div>
        </div>
      </div>
    </Transition>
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
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.2s;
}
.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}
</style>
