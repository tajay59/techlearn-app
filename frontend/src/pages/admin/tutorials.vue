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
import DataTable from '@/components/admin/DataTable.vue'
import LocksPanel from '@/components/admin/LocksPanel.vue'
import TracksPanel from '@/components/admin/TracksPanel.vue'
import StatusChip from '@/components/shared/StatusChip.vue'
import { useConfirm } from '@/composables/useConfirm'
import { useToast } from '@/composables/useToast'
import { apiErrorMessage } from '@/utils/apiError'
import { archiveQuestion } from '@/utils/questions'

const auth = useAuthStore()
const confirm = useConfirm()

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
const toast = useToast()

// ── Tab ───────────────────────────────────────────────────────────────────────

const activeTab = ref<'tutorials' | 'tracks' | 'locks'>('tutorials')

const tracks = ref<Track[]>([])
const tracksPanel = ref<InstanceType<typeof TracksPanel> | null>(null)
const locks = ref(0)

// ── Helpers ───────────────────────────────────────────────────────────────────

function showToast(msg: string, type: 'ok' | 'err') {
  toast.add({ severity: type === 'ok' ? 'success' : 'error', summary: msg, life: 3500 })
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
  if (s !== 'archived' && role === 'admin') actions.push({ label: 'Archive', action: 'archive' })
  if (s === 'archived' && role === 'admin')
    actions.push({ label: 'Back to draft', action: 'unarchive' })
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

onMounted(fetchTutorials)

async function doAction(t: Tutorial, action: string) {
  if (action === 'delete') {
    return deleteTutorial(t.id)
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

async function deleteTutorial(id: string) {
  const yes = await confirm({
    title: 'Delete tutorial?',
    message:
      'The tutorial goes for good, with all its versions, readers’ progress and the notifications about it. The audit log keeps its title and who deleted it.',
    accept: 'Delete permanently',
    danger: true,
  })
  if (!yes) return
  try {
    await api.delete(`/tutorials/${id}`)
    await fetchTutorials()
    showToast('Tutorial deleted', 'ok')
  } catch (err: any) {
    showToast(apiErrorMessage(err) ?? 'Delete failed', 'err')
  }
}
const columns = [
  { key: 'title', label: 'Title', class: 'w-full max-w-0' },
  { key: 'category', label: 'Category', class: 'max-lg:!hidden' },
  { key: 'status', label: 'Status' },
  { key: 'updated', label: 'Updated', class: 'whitespace-nowrap' },
  { key: 'actions', label: 'Actions', quiet: true },
]
</script>

<template>
  <AdminLayout title="Tutorial management">
    <template #actions>
      <RouterLink v-if="activeTab === 'tutorials'" to="/builder/new" class="btn btn-primary">
        <AppIcon icon="add-outline" size="17" /> New tutorial
      </RouterLink>
      <button
        v-else-if="activeTab === 'tracks' && (auth.role === 'admin' || auth.role === 'editor')"
        type="button"
        class="btn btn-primary"
        @click="tracksPanel?.create()"
      >
        <AppIcon icon="add-outline" size="17" /> New track
      </button>
    </template>

    <div class="mb-5 flex gap-6 overflow-x-auto border-b border-b-border">
      <button
        type="button"
        class="tab"
        :aria-pressed="activeTab === 'tutorials'"
        @click="activeTab = 'tutorials'"
      >
        Tutorials <span class="count">{{ tutorials.length }}</span>
      </button>
      <button
        type="button"
        class="tab"
        :aria-pressed="activeTab === 'tracks'"
        @click="activeTab = 'tracks'"
      >
        Tracks <span class="count">{{ tracks.length }}</span>
      </button>
      <button
        v-if="auth.role === 'admin'"
        type="button"
        class="tab"
        :aria-pressed="activeTab === 'locks'"
        @click="activeTab = 'locks'"
      >
        Locks <span v-if="locks" class="count">{{ locks }}</span>
      </button>
    </div>

    <template v-if="activeTab === 'tutorials'">
      <div class="mb-3 flex flex-wrap items-center gap-x-4 gap-y-3">
        <div
          class="-mx-1 flex max-w-full gap-1 overflow-x-auto p-1"
          role="group"
          aria-label="Status"
        >
          <button
            v-for="f in STATUS_FILTERS"
            :key="f.key"
            type="button"
            class="pick"
            :aria-pressed="statusFilter === f.key"
            @click="statusFilter = f.key"
          >
            {{ f.label }} <span v-if="counts[f.key]" class="count">{{ counts[f.key] }}</span>
          </button>
        </div>
        <div class="relative w-full sm:ml-auto sm:w-60">
          <AppIcon
            icon="search-outline"
            size="17"
            class="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-b-muted"
          />
          <input
            v-model="search"
            type="search"
            aria-label="Search tutorials"
            placeholder="Search…"
            class="field !pl-9"
          />
        </div>
      </div>

      <DataTable
        label="Tutorials"
        :columns="columns"
        :rows="filtered"
        row-key="id"
        :loading="loading"
      >
        <template #empty>
          <p>{{ search ? 'No tutorials match your search' : 'No tutorials in this status' }}</p>
          <RouterLink
            v-if="statusFilter === 'all' && !search"
            to="/builder/new"
            class="link mt-3 inline-block"
            >Create the first tutorial</RouterLink
          >
        </template>
        <template #cell-title="{ row }">
          <p class="line-clamp-2 font-medium">{{ row.title }}</p>
          <p
            v-if="row.description"
            class="mt-0.5 truncate text-[13px] text-b-muted sm:max-lg:hidden"
          >
            {{ row.description }}
          </p>
        </template>
        <template #cell-category="{ row }">
          <span class="whitespace-nowrap text-b-ink2">{{ row.category || '—' }}</span>
        </template>
        <template #cell-status="{ row }">
          <StatusChip :status="row.status" :label="statusLabel(row.status)" />
        </template>
        <template #cell-updated="{ row }">
          <span class="font-mono text-[12px] text-b-ink2">{{ fmtRelative(row.updated_at) }}</span>
          <span
            v-if="row.published_at"
            class="block font-mono text-[12px] text-b-muted max-sm:ml-3 max-sm:inline"
            >Published {{ fmtDate(row.published_at) }}</span
          >
        </template>
        <template #cell-actions="{ row }">
          <div class="flex items-center gap-1 max-sm:-mr-2 max-sm:flex-wrap justify-end">
            <button
              v-for="act in availableActions(row)"
              :key="act.action"
              type="button"
              class="btn btn-sm btn-quiet"
              :class="act.danger && '!text-st-danger'"
              :disabled="actioning === `${row.id}:${act.action}`"
              @click="doAction(row, act.action)"
            >
              {{ actioning === `${row.id}:${act.action}` ? '…' : act.label }}
            </button>
            <RouterLink
              v-if="row.status === 'in_review' || row.status === 'approved'"
              :to="`/review/${row.id}`"
              class="btn btn-sm"
              title="See the version under review"
              >Review</RouterLink
            >
            <RouterLink
              v-if="row.status === 'published'"
              :to="`/tutorial/${row.slug}`"
              target="_blank"
              class="btn-icon"
              title="View live"
              aria-label="View live"
            >
              <AppIcon icon="open-in-new-outline" size="17" />
            </RouterLink>
            <RouterLink
              :to="`/builder/${row.id}`"
              class="btn-icon"
              title="Open in builder"
              aria-label="Open in builder"
            >
              <AppIcon icon="edit-outline" size="17" />
            </RouterLink>
          </div>
        </template>
      </DataTable>
    </template>

    <LocksPanel v-else-if="activeTab === 'locks'" v-model:count="locks" />

    <!-- Kept alive: it has the number of tracks for its tab -->
    <TracksPanel v-show="activeTab === 'tracks'" ref="tracksPanel" v-model="tracks" />
  </AdminLayout>
</template>
