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
import { useConfirm } from '@/composables/useConfirm'
import { apiErrorMessage } from '@/utils/apiError'
import { archiveQuestion } from '@/utils/questions'

const auth = useAuthStore()
const confirm = useConfirm()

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
  add: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>`,
  check_circle: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>`,
  error: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>`,
  progress_activity: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-6.219-8.56"/></svg>`,
  refresh: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/></svg>`,
  lock_open: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 9.9-1"/></svg>`,
  lock: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>`,
  search: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>`,
  edit: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>`,
  open_in_new: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>`,
  delete: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/></svg>`,
  route: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="6" cy="19" r="3"/><path d="M9 19h8.5c.4 0 .9-.2 1.2-.5l2.3-2.3c.3-.3.5-.8.5-1.2V6.5c0-.4-.2-.9-.5-1.2l-2.3-2.3c-.3-.3-.8-.5-1.2-.5H9"/><path d="M6 16V7a2 2 0 0 1 2-2h1"/></svg>`,
}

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
  unarchive: 'Tutorial is a draft again',
}

// Actions available per status + role
function availableActions(t: Tutorial): { label: string; action: string; danger?: boolean }[] {
  const role = auth.role ?? ''
  const s = t.status
  const actions: { label: string; action: string; danger?: boolean }[] = []

  if (s === 'in_review' && (role === 'editor' || role === 'admin')) {
    actions.push({ label: 'Approve', action: 'approve' })
  }
  if (s === 'approved' && role === 'admin') actions.push({ label: 'Publish', action: 'publish' })
  if ((s === 'in_review' || s === 'approved') && (role === 'editor' || role === 'admin'))
    actions.push({ label: 'Request changes', action: 'request-changes' })
  if (s === 'published' && role === 'admin')
    actions.push({ label: 'Unpublish', action: 'unpublish' })
  if (s !== 'archived' && role === 'admin')
    actions.push({ label: 'Archive', action: 'archive', danger: true })
  if (s === 'archived' && role === 'admin')
    actions.push({ label: 'Back to draft', action: 'unarchive' })
  if (role === 'admin') actions.push({ label: 'Delete', action: 'delete', danger: true })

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
  if (action === 'archive' && !(await confirm(archiveQuestion('tutorial', t.title, t.status))))
    return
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
              <span
                class="w-4 h-4 flex items-center absolute left-2.5 top-1/2 -translate-y-1/2 text-gray-400"
                v-html="SVG.search"
              ></span>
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
              <span class="w-4 h-4 flex items-center" v-html="SVG.add"></span>
              New tutorial
            </RouterLink>
          </template>
          <template v-else-if="activeTab === 'tracks'">
            <button
              v-if="auth.role === 'admin' || auth.role === 'editor'"
              class="flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold bg-blue-600 text-white hover:bg-blue-700 transition-colors"
              @click="openNewTrack"
            >
              <span class="w-4 h-4 flex items-center" v-html="SVG.add"></span>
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
          <span
            class="w-4 h-4 flex items-center"
            v-html="toast.type === 'ok' ? SVG.check_circle : SVG.error"
          ></span>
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
            <span class="w-3.5 h-3.5 flex items-center" v-html="SVG.article"></span>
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
            <span class="w-3.5 h-3.5 flex items-center" v-html="SVG.route"></span>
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
            <span class="w-3.5 h-3.5 flex items-center" v-html="SVG.lock"></span>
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
            <span
              class="w-12 h-12 flex items-center text-gray-200 mb-4"
              v-html="SVG.article"
            ></span>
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
                        <span class="w-4 h-4 flex items-center" v-html="SVG.edit"></span>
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
                        <span class="w-4 h-4 flex items-center" v-html="SVG.open_in_new"></span>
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
                          <span
                            v-if="actioning === `${t.id}:${act.action}`"
                            class="w-3 h-3 flex items-center animate-spin"
                            v-html="SVG.progress_activity"
                          ></span>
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
              <span
                class="w-3.5 h-3.5 flex items-center"
                :class="locksLoading ? 'animate-spin' : ''"
                v-html="SVG.refresh"
              ></span>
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
            <span
              class="w-12 h-12 flex items-center text-gray-200 mb-4"
              v-html="SVG.lock_open"
            ></span>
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
                      <span
                        v-if="releasing === lk.tutorial_id"
                        class="w-3.5 h-3.5 flex items-center animate-spin"
                        v-html="SVG.progress_activity"
                      ></span>
                      <span
                        v-else
                        class="w-3.5 h-3.5 flex items-center"
                        v-html="SVG.lock_open"
                      ></span>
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
            <span class="w-12 h-12 flex items-center text-gray-200 mb-4" v-html="SVG.route"></span>
            <p class="text-sm text-gray-400 mb-4">
              No tracks yet. Tracks organise tutorials into learning paths.
            </p>
            <button
              v-if="auth.role === 'admin' || auth.role === 'editor'"
              class="flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold bg-blue-600 text-white hover:bg-blue-700 transition-colors"
              @click="openNewTrack"
            >
              <span class="w-4 h-4 flex items-center" v-html="SVG.add"></span>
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
                        <span class="w-4 h-4 flex items-center" v-html="SVG.edit"></span>
                      </button>
                      <button
                        v-if="auth.role === 'admin'"
                        class="p-1.5 rounded-lg text-gray-400 hover:text-red-600 hover:bg-red-50 transition-colors"
                        title="Delete track"
                        @click="trackDeleteId = tr.id"
                      >
                        <span class="w-4 h-4 flex items-center" v-html="SVG.delete"></span>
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
            This permanently removes the tutorial, all its pages, blocks, and version history.
            Readers will lose all progress. This cannot be undone.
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
              <span
                v-if="trackSaving"
                class="w-3.5 h-3.5 flex items-center animate-spin"
                v-html="SVG.progress_activity"
              ></span>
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
