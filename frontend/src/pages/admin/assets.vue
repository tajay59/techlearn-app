<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["admin", "editor"] } }
</route>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import api from '@/composables/useApi'
import { useAssets, fmtSize, type Asset } from '@/composables/useAssets'
import { useConfirm } from '@/composables/useConfirm'
import { useToast } from '@/composables/useToast'
import { useUploadQueue } from '@/composables/useUploadQueue'
import AdminDialog from '@/components/admin/AdminDialog.vue'
import AssetGrid from '@/components/admin/assets/AssetGrid.vue'
import AssetTable from '@/components/admin/assets/AssetTable.vue'
import AssetTrash from '@/components/admin/assets/AssetTrash.vue'
import UploadQueue from '@/components/admin/assets/UploadQueue.vue'
import AssetDetailPanel from '@/components/admin/AssetDetailPanel.vue'
import AdminLayout from '@/components/admin/AdminLayout.vue'
import { apiErrorMessage, apiProblem, problemKind } from '@/utils/apiError'
import { inUseQuestion } from '@/utils/questions'

// ── Types ──────────────────────────────────────────────────────────────────

interface WorkerStatus {
  total: number
  active: number
  jobs: { asset_id: string; progress: number }[]
}

// ── Composable ─────────────────────────────────────────────────────────────

const {
  assets,
  loading: assetsLoading,
  nextCursor,
  hasMore,
  total,
  trashAssets,
  fetchPage,
  fetchMore,
  fetchTrash,
  patchAsset,
  retryTranscode,
  restoreAsset,
  addTag,
  removeTag,
  fetchAllTags,
} = useAssets()

// ── State ──────────────────────────────────────────────────────────────────

const workers = ref<WorkerStatus>({ total: 4, active: 0, jobs: [] })
const loading = ref(true)
type TypeFilter = 'all' | 'image' | 'video' | 'pdf' | 'trash'
const typeFilter = ref<TypeFilter>('all')
const viewMode = ref<'grid' | 'list'>('grid')
const toast = useToast()
const confirm = useConfirm()
const deleting = ref(false)
const dragover = ref(false)
const fileInput = ref<HTMLInputElement | null>(null)
const searchInput = ref<HTMLInputElement | null>(null)

const {
  uploadQueue,
  queueOpen,
  uploading,
  queueHasItems,
  addToQueue,
  cancelCurrentUpload,
  clearDoneRows,
} = useUploadQueue(asset => {
  assets.value = [asset, ...assets.value.filter(a => a.id !== asset.id)]
  total.value += 1
  if (hasActiveTranscodes.value) startPoll()
})
/** How many files are still to go, or all of them when none are. */
const queueCount = computed(
  () =>
    uploadQueue.value.filter(r => !['done', 'error', 'cancelled'].includes(r.status)).length ||
    uploadQueue.value.length,
)

// in-use second-confirm
const inUseTutorials = ref<Array<{ id: string; title: string }>>([])
const inUsePlaces = ref<string[]>([]) // other places than tutorials: a shop product, a series
const inUseTarget = ref<Asset | null>(null)
// Kept while the dialog fades out
const inUseShown = ref<Asset | null>(null)
watch(inUseTarget, asset => {
  if (asset) inUseShown.value = asset
})

// trash
const restoring = ref<string | null>(null)

// Search + sort + tag + purpose filter
const searchQ = ref('')
const sortBy = ref<'newest' | 'oldest' | 'largest' | 'smallest' | 'name'>('newest')
const activeTag = ref<string | null>(null)
const allTags = ref<string[]>([])
const purposeFilter = ref<string | null>(null)

const PURPOSE_OPTS = [
  { value: null, label: 'All purposes' },
  { value: 'general', label: 'General' },
  { value: 'product', label: 'Product' },
  { value: 'tutorial', label: 'Tutorial' },
] as const

const SORT_OPTS = [
  { value: 'newest', label: 'Newest first' },
  { value: 'oldest', label: 'Oldest first' },
  { value: 'largest', label: 'Largest first' },
  { value: 'smallest', label: 'Smallest first' },
  { value: 'name', label: 'Name A–Z' },
] as const

let searchDebounce: ReturnType<typeof setTimeout> | null = null

function onSearchInput(val: string) {
  searchQ.value = val
  if (searchDebounce) clearTimeout(searchDebounce)
  searchDebounce = setTimeout(() => fetchAssets(), 300)
}

watch(sortBy, () => fetchAssets())
watch(purposeFilter, () => fetchAssets())

// Detail panel (lightbox)
const detailAsset = ref<Asset | null>(null)
const detailIndex = computed(() => {
  if (!detailAsset.value) return -1
  const list = typeFilter.value === 'trash' ? trashAssets.value : filtered.value
  return list.findIndex(a => a.id === detailAsset.value!.id)
})
const detailHasPrev = computed(() => detailIndex.value > 0)
const detailHasNext = computed(() => {
  const list = typeFilter.value === 'trash' ? trashAssets.value : filtered.value
  return detailIndex.value >= 0 && detailIndex.value < list.length - 1
})

let detailSaves = 0 // changes made in the panel

function openDetail(asset: Asset) {
  const saves = detailSaves
  detailAsset.value = asset
  // Refresh in background so ref_count, tags, etc. are authoritative
  api
    .get(`/assets/${asset.id}`)
    .then(res => {
      // An answer from before a change would take it off the panel again
      if (detailAsset.value?.id === asset.id && saves === detailSaves) {
        detailAsset.value = res.data
      }
    })
    .catch(() => {
      /* non-critical — list-time data still shown */
    })
}
function closeDetail() {
  detailAsset.value = null
}

function detailPrev() {
  if (!detailHasPrev.value) return
  const list = typeFilter.value === 'trash' ? trashAssets.value : filtered.value
  openDetail(list[detailIndex.value - 1])
}

function detailNext() {
  if (!detailHasNext.value) return
  const list = typeFilter.value === 'trash' ? trashAssets.value : filtered.value
  openDetail(list[detailIndex.value + 1])
}

async function detailPatch(id: string, data: { alt_text?: string; original_name?: string }) {
  detailSaves++
  await patchAsset(id, data)
  if (detailAsset.value?.id === id) {
    detailAsset.value = { ...detailAsset.value, ...data }
  }
}

async function detailAddTag(id: string, tag: string) {
  detailSaves++
  await addTag(id, tag)
  if (detailAsset.value?.id === id) {
    const cur = detailAsset.value.tags ?? []
    if (!cur.includes(tag)) {
      detailAsset.value = { ...detailAsset.value, tags: [...cur, tag] }
    }
  }
  // refresh global tag list so new tag appears in filter pills
  await refreshTags()
}

async function detailRemoveTag(id: string, tag: string) {
  detailSaves++
  await removeTag(id, tag)
  if (detailAsset.value?.id === id) {
    detailAsset.value = {
      ...detailAsset.value,
      tags: (detailAsset.value.tags ?? []).filter(t => t !== tag),
    }
  }
  await refreshTags()
}

function detailDelete(asset: Asset) {
  closeDetail()
  askDelete(asset)
}

// storage quota
const usageBytes = ref(0)
const quotaGb = ref(0)
const usagePct = computed(() =>
  quotaGb.value > 0 ? Math.round((usageBytes.value / (quotaGb.value * 1024 ** 3)) * 100) : 0,
)

async function fetchUsage() {
  try {
    const res = await api.get('/assets/usage')
    usageBytes.value = res.data.used_bytes
    quotaGb.value = res.data.quota_gb
  } catch {
    // non-critical — swallow silently
  }
}

let pollTimer: ReturnType<typeof setInterval> | null = null

// ── Counts for filter tabs (from loaded items — updates after each fetch) ──

const counts = computed(() => ({
  all: total.value,
  image: assets.value.filter(a => a.asset_type === 'image').length,
  video: assets.value.filter(a => a.asset_type === 'video').length,
  pdf: assets.value.filter(a => a.asset_type === 'pdf').length,
}))

// Backend already type-filters; this is just a local safety net
const filtered = computed(() => assets.value)

// ── Data fetching ──────────────────────────────────────────────────────────

function currentFetchOpts() {
  return {
    type: typeFilter.value !== 'all' ? typeFilter.value : null,
    q: searchQ.value.trim() || null,
    sort: sortBy.value,
    tag: activeTag.value,
    purpose: purposeFilter.value,
  }
}

async function refreshTags() {
  try {
    allTags.value = await fetchAllTags()
  } catch {
    /* non-critical */
  }
}

function setActiveTag(tag: string | null) {
  activeTag.value = tag
  fetchAssets()
}

async function fetchAssets() {
  loading.value = true
  try {
    if (typeFilter.value === 'trash') {
      await fetchTrash()
    } else {
      const [, workersRes] = await Promise.all([
        fetchPage(currentFetchOpts()),
        api
          .get('/assets/workers/status')
          .catch(() => ({ data: { total: 4, active: 0, jobs: [] } })),
      ])
      workers.value = workersRes.data
    }
  } catch {
    showToast('Failed to load assets', 'err')
  } finally {
    loading.value = false
  }
}

function setTypeFilter(tab: TypeFilter) {
  typeFilter.value = tab
  activeTag.value = null
  purposeFilter.value = null
  fetchAssets()
}

async function loadMore() {
  if (!nextCursor.value || assetsLoading.value) return
  await fetchMore(currentFetchOpts())
}

const hasActiveTranscodes = computed(() =>
  assets.value.some(a => a.transcode_status === 'processing' || a.transcode_status === 'pending'),
)

function startPoll() {
  if (pollTimer) return
  pollTimer = setInterval(() => {
    if (hasActiveTranscodes.value) {
      fetchAssets()
    } else {
      stopPoll()
    }
  }, 5_000)
}

function stopPoll() {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

onMounted(async () => {
  await Promise.all([fetchAssets(), fetchUsage(), refreshTags()])
  if (hasActiveTranscodes.value) startPoll()
})

onUnmounted(stopPoll)

// ── Toast ──────────────────────────────────────────────────────────────────

function showToast(msg: string, type: 'ok' | 'err') {
  toast.add({ severity: type === 'ok' ? 'success' : 'error', summary: msg, life: 3000 })
}

// ── Drop / file-input glue ─────────────────────────────────────────────────

function handleFiles(files: FileList | null) {
  if (fileInput.value) fileInput.value.value = ''
  addToQueue(files)
}

function onDrop(e: DragEvent) {
  dragover.value = false
  addToQueue(e.dataTransfer?.files ?? null)
}

// ── Delete ─────────────────────────────────────────────────────────────────

async function askDelete(asset: Asset) {
  const yes = await confirm({
    title: 'Move to trash?',
    message: `${asset.original_name} will be moved to trash and permanently deleted after 7 days.`,
    accept: 'Move to trash',
    danger: true,
  })
  if (yes) await moveToTrash(asset)
}

/** `force`: also when a tutorial, a product or a series uses the file. */
async function moveToTrash(target: Asset, force = false) {
  deleting.value = true
  try {
    await api.delete(`/assets/${target.id}${force ? '?force=true' : ''}`)
    assets.value = assets.value.filter(a => a.id !== target.id)
    showToast('Asset moved to trash', 'ok')
    inUseTarget.value = null
  } catch (err: any) {
    if (problemKind(err) === 'file-in-use') {
      const data = err.response.data
      inUseTutorials.value = data?.tutorials ?? []
      inUsePlaces.value = data?.places ?? []
      inUseTarget.value = target
    } else {
      showToast('Delete failed', 'err')
    }
  } finally {
    deleting.value = false
  }
}

// trash actions
async function onRestore(asset: Asset) {
  restoring.value = asset.id
  try {
    await restoreAsset(asset.id)
    trashAssets.value = trashAssets.value.filter(a => a.id !== asset.id)
    showToast('Asset restored', 'ok')
  } catch {
    showToast('Restore failed', 'err')
  } finally {
    restoring.value = null
  }
}

async function deleteForever(asset: Asset) {
  const yes = await confirm({
    title: 'Permanently delete?',
    message: `${asset.original_name} and all its files will be permanently deleted. This cannot be undone.`,
    accept: 'Delete forever',
    danger: true,
  })
  if (!yes) return
  try {
    await api.delete(`/assets/${asset.id}/permanent`)
    trashAssets.value = trashAssets.value.filter(a => a.id !== asset.id)
    showToast('Asset permanently deleted', 'ok')
  } catch {
    showToast('Delete failed', 'err')
  }
}

const retryingId = ref<string | null>(null)

const saveAlt = (asset: Asset, alt_text: string) => patchAsset(asset.id, { alt_text })

// ── Retry transcode ────────────────────────────────────────────────────────

async function onRetry(asset: Asset) {
  retryingId.value = asset.id
  try {
    await retryTranscode(asset.id)
    showToast('Transcode re-queued', 'ok')
  } catch {
    showToast('Retry failed', 'err')
  } finally {
    retryingId.value = null
  }
}

// ── Helpers ────────────────────────────────────────────────────────────────

const workerLabel = computed(() => {
  const { total, active } = workers.value
  const idle = total - active
  return `workers ${active}/${total} ${idle === total ? 'idle' : 'busy'}`
})

// ── Multi-select ───────────────────────────────────────────────────────────

const selectedIds = ref<Set<string>>(new Set())
const bulkTagInput = ref('')
const bulkTagOpen = ref(false)
const bulkActioning = ref(false)

const selectedCount = computed(() => selectedIds.value.size)
const allSelected = computed(
  () => filtered.value.length > 0 && filtered.value.every(a => selectedIds.value.has(a.id)),
)
const selectionActive = computed(() => selectedIds.value.size > 0)

function toggleSelect(id: string) {
  const s = new Set(selectedIds.value)
  if (s.has(id)) s.delete(id)
  else s.add(id)
  selectedIds.value = s
}

/** Every file on the page, or in the trash. */
function toggleAllInTrash() {
  if (selectedIds.value.size === trashAssets.value.length) clearSelection()
  else selectedIds.value = new Set(trashAssets.value.map(a => a.id))
}

function toggleSelectAll() {
  if (allSelected.value) {
    selectedIds.value = new Set()
  } else {
    selectedIds.value = new Set(filtered.value.map(a => a.id))
  }
}

function clearSelection() {
  selectedIds.value = new Set()
  bulkTagOpen.value = false
  bulkTagInput.value = ''
}

/** False when some files are in use and the person leaves them where they are. */
async function moveAllToTrash(ids: string[]): Promise<boolean> {
  try {
    await api.post('/assets/bulk-delete', { ids })
    return true
  } catch (err) {
    const problem = apiProblem(err)
    if (problemKind(err) !== 'file-in-use' || !problem) throw err
    if (!(await confirm(inUseQuestion(problem, ids.length)))) return false
    await api.post('/assets/bulk-delete', { ids, force: true })
    return true
  }
}

async function bulkDelete() {
  if (!selectedIds.value.size) return
  bulkActioning.value = true
  try {
    const ids = [...selectedIds.value]
    if (!(await moveAllToTrash(ids))) return
    assets.value = assets.value.filter(a => !selectedIds.value.has(a.id))
    total.value = Math.max(0, total.value - ids.length)
    showToast(`${ids.length} asset${ids.length !== 1 ? 's' : ''} moved to trash`, 'ok')
    clearSelection()
  } catch (err) {
    showToast(apiErrorMessage(err) ?? 'Bulk delete failed', 'err')
  } finally {
    bulkActioning.value = false
  }
}

async function bulkRestore() {
  if (!selectedIds.value.size) return
  bulkActioning.value = true
  try {
    const ids = [...selectedIds.value]
    await Promise.all(ids.map(id => restoreAsset(id)))
    trashAssets.value = trashAssets.value.filter(a => !selectedIds.value.has(a.id))
    showToast(`${ids.length} asset${ids.length !== 1 ? 's' : ''} restored`, 'ok')
    clearSelection()
  } catch {
    showToast('Bulk restore failed', 'err')
  } finally {
    bulkActioning.value = false
  }
}

async function bulkAddTag() {
  const tag = bulkTagInput.value.trim().toLowerCase().replace(/\s+/g, '-')
  if (!tag || !selectedIds.value.size) return
  bulkActioning.value = true
  try {
    const ids = [...selectedIds.value]
    await Promise.all(ids.map(id => addTag(id, tag)))
    await refreshTags()
    showToast(`Tag "${tag}" added to ${ids.length} asset${ids.length !== 1 ? 's' : ''}`, 'ok')
    bulkTagInput.value = ''
    bulkTagOpen.value = false
  } catch {
    showToast('Bulk tag failed', 'err')
  } finally {
    bulkActioning.value = false
  }
}

function clearSearch() {
  onSearchInput('')
  searchInput.value?.focus()
}

// Clear selection on filter/search change
watch([typeFilter, searchQ, activeTag, purposeFilter], clearSelection)
</script>

<template>
  <AdminLayout title="Asset library">
    <template #meta>
      <div v-if="quotaGb > 0" class="mt-1 flex items-center gap-2.5 text-b-muted">
        <span class="font-mono text-[12px]">{{ fmtSize(usageBytes) }} / {{ quotaGb }} GB</span>
        <span class="h-1.5 w-24 overflow-hidden rounded-full bg-b-surface2" aria-hidden="true">
          <span
            class="block h-full rounded-full"
            :class="usagePct >= 90 ? 'bg-st-danger' : usagePct >= 70 ? 'bg-st-warning' : 'bg-brand'"
            :style="{ width: `${Math.min(usagePct, 100)}%` }"
          />
        </span>
      </div>
    </template>
    <template #actions>
      <button
        v-if="queueHasItems"
        type="button"
        class="btn"
        :aria-expanded="queueOpen"
        :aria-label="`Upload queue: ${queueCount}`"
        @click="queueOpen = !queueOpen"
      >
        <AppIcon icon="upload-file-outline" size="17" />
        <span class="count">{{ queueCount }}</span>
      </button>
      <button type="button" class="btn btn-primary" @click="fileInput?.click()">
        <AppIcon icon="upload-outline" size="17" /> Upload
      </button>
      <input
        ref="fileInput"
        type="file"
        multiple
        accept="image/*,video/*,application/pdf"
        class="hidden"
        @change="handleFiles(($event.target as HTMLInputElement).files)"
      />
    </template>

    <div class="mb-4 flex gap-6 overflow-x-auto border-b border-b-border">
      <button
        v-for="tab in ['all', 'image', 'video', 'pdf'] as const"
        :key="tab"
        type="button"
        class="tab"
        :aria-pressed="typeFilter === tab"
        @click="setTypeFilter(tab)"
      >
        {{ tab === 'image' ? 'IMG' : tab === 'video' ? 'VID' : tab.toUpperCase() }}
        <span class="count">{{ counts[tab] }}</span>
      </button>
      <button
        type="button"
        class="tab ml-auto"
        :aria-pressed="typeFilter === 'trash'"
        @click="setTypeFilter('trash')"
      >
        <AppIcon icon="delete-outline" size="17" /> Trash
      </button>
    </div>

    <template v-if="typeFilter !== 'trash'">
      <div class="mb-3 flex flex-wrap items-center gap-3">
        <div class="relative w-full sm:w-64">
          <AppIcon
            icon="search-outline"
            size="17"
            class="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-b-muted"
          />
          <input
            ref="searchInput"
            :value="searchQ"
            type="search"
            aria-label="Search by name"
            placeholder="Search by name…"
            class="search field !px-9"
            @input="onSearchInput(($event.target as HTMLInputElement).value)"
            @keydown.escape.prevent="clearSearch"
          />
          <button
            v-if="searchQ"
            type="button"
            class="btn-icon absolute right-1 top-1/2 -translate-y-1/2"
            aria-label="Clear search"
            @click="clearSearch"
          >
            <AppIcon icon="close-outline" size="17" />
          </button>
        </div>
        <select v-model="sortBy" aria-label="Sort by" class="field max-sm:flex-[1_1_40%] sm:!w-40">
          <option v-for="opt in SORT_OPTS" :key="opt.value" :value="opt.value">
            {{ opt.label }}
          </option>
        </select>
        <select
          v-model="purposeFilter"
          aria-label="Purpose"
          class="field max-sm:flex-[1_1_40%] sm:!w-40"
        >
          <option v-for="opt in PURPOSE_OPTS" :key="String(opt.value)" :value="opt.value">
            {{ opt.label }}
          </option>
        </select>
        <span v-if="searchQ || purposeFilter" class="count" role="status"
          >{{ total }} result{{ total !== 1 ? 's' : '' }}</span
        >
        <div class="flex gap-1 sm:ml-auto" role="group" aria-label="View">
          <button
            v-for="mode in ['grid', 'list'] as const"
            :key="mode"
            type="button"
            class="pick"
            :aria-pressed="viewMode === mode"
            @click="viewMode = mode"
          >
            {{ mode }}
          </button>
        </div>
      </div>

      <div
        v-if="allTags.length"
        class="mb-4 flex flex-wrap items-center gap-1"
        role="group"
        aria-label="Tags"
      >
        <span class="mr-1.5 text-[13px] text-b-muted">Tags</span>
        <button
          type="button"
          class="pick"
          :aria-pressed="activeTag === null"
          @click="setActiveTag(null)"
        >
          All
        </button>
        <button
          v-for="tag in allTags"
          :key="tag"
          type="button"
          class="pick font-mono !text-[12px]"
          :aria-pressed="activeTag === tag"
          @click="setActiveTag(activeTag === tag ? null : tag)"
        >
          {{ tag }}
        </button>
      </div>

      <button
        type="button"
        class="mb-5 flex w-full flex-wrap items-center gap-x-4 gap-y-1 rounded-brand border border-dashed px-4 py-3 text-left transition-colors hover:border-b-ink2"
        :class="dragover ? 'border-brand bg-brand/8' : 'border-b-subtle bg-b-card'"
        @dragover.prevent="dragover = true"
        @dragleave="dragover = false"
        @drop.prevent="onDrop"
        @click="fileInput?.click()"
      >
        <AppIcon icon="upload-file-outline" size="22" class="text-b-muted" />
        <span class="min-w-0 flex-1">
          <span class="block text-[14px] font-medium">Drop files or click to upload</span>
          <span class="block text-[13px] text-b-muted"
            >IMG → WebP + srcset · VID → 480p / 720p / 1080p via FFmpeg · 2 GB max</span
          >
        </span>
        <span class="font-mono text-[12px] text-b-muted max-sm:hidden">{{ workerLabel }}</span>
      </button>
    </template>

    <!-- What to do with the files that are ticked -->
    <Transition name="bulk-bar">
      <div
        v-if="selectionActive"
        class="panel sticky top-[72px] z-10 mb-4 flex flex-wrap items-center gap-2 !border-b-border2 px-3 py-2 max-md:top-14"
        role="group"
        aria-label="Selected files"
      >
        <label
          v-if="typeFilter !== 'trash'"
          class="flex cursor-pointer items-center gap-2.5 text-[14px] font-medium"
        >
          <input
            type="checkbox"
            class="size-[18px] accent-brand"
            :checked="allSelected"
            :aria-label="allSelected ? 'Deselect all' : 'Select all'"
            @change="toggleSelectAll"
          />
          {{ selectedCount }} selected
        </label>
        <span v-else class="text-[14px] font-medium">{{ selectedCount }} selected</span>
        <span class="flex-1" />
        <template v-if="typeFilter !== 'trash'">
          <form v-if="bulkTagOpen" class="flex items-center gap-2" @submit.prevent="bulkAddTag">
            <input
              v-model="bulkTagInput"
              type="text"
              :aria-label="`Tag ${selectedCount} asset${selectedCount !== 1 ? 's' : ''}`"
              placeholder="e.g. hero-image"
              maxlength="64"
              class="field field-sm !w-40"
              @keydown.escape.prevent="bulkTagOpen = false"
            />
            <button
              type="submit"
              class="btn btn-sm"
              :disabled="!bulkTagInput.trim() || bulkActioning"
            >
              Add
            </button>
          </form>
          <button v-else type="button" class="btn btn-sm" @click="bulkTagOpen = true">
            <AppIcon icon="sell-outline" size="16" /> Add tag
          </button>
          <button
            type="button"
            class="btn btn-sm btn-danger"
            :disabled="bulkActioning"
            @click="bulkDelete"
          >
            <AppIcon icon="delete-outline" size="16" /> Delete
          </button>
        </template>
        <button
          v-else
          type="button"
          class="btn btn-sm"
          :disabled="bulkActioning"
          @click="bulkRestore"
        >
          <AppIcon icon="restore-from-trash-outline" size="16" /> Restore
        </button>
        <button
          type="button"
          class="btn-icon"
          title="Clear selection"
          aria-label="Clear selection"
          @click="clearSelection"
        >
          <AppIcon icon="close-outline" size="17" />
        </button>
      </div>
    </Transition>

    <div
      v-if="loading"
      role="status"
      aria-label="Loading"
      class="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4"
    >
      <div v-for="n in 8" :key="n" class="skeleton aspect-square" />
    </div>

    <AssetTrash
      v-else-if="typeFilter === 'trash'"
      :assets="trashAssets"
      :selected="selectedIds"
      :restoring="restoring"
      @toggle="toggleSelect"
      @toggle-all="toggleAllInTrash"
      @restore="onRestore"
      @delete="deleteForever"
    />

    <div v-else-if="filtered.length === 0" class="panel px-6 py-16 text-center">
      <template v-if="searchQ">
        <p class="text-[15px] font-medium">No results for "{{ searchQ }}"</p>
        <p class="mt-1 text-[13.5px] text-b-muted">
          Try a different search term or clear the filter.
        </p>
      </template>
      <template v-else-if="activeTag">
        <p class="text-[15px] font-medium">No assets tagged "{{ activeTag }}"</p>
        <button type="button" class="link mt-2 text-[14px]" @click="setActiveTag(null)">
          Clear tag filter
        </button>
      </template>
      <p v-else-if="typeFilter !== 'all'" class="text-[14px] text-b-muted">
        No {{ typeFilter === 'image' ? 'images' : typeFilter === 'video' ? 'videos' : 'PDFs' }} yet.
      </p>
      <p v-else class="text-[14px] text-b-muted">No assets yet — upload one above.</p>
    </div>

    <component
      :is="viewMode === 'grid' ? AssetGrid : AssetTable"
      v-else
      :assets="filtered"
      :selected="selectedIds"
      :retrying="retryingId"
      :save-alt="saveAlt"
      @toggle="toggleSelect"
      @toggle-all="toggleSelectAll"
      @open="openDetail"
      @retry="onRetry"
      @delete="askDelete"
    />

    <div
      v-if="hasMore && typeFilter !== 'trash'"
      class="mt-6 flex items-center justify-center gap-4"
    >
      <button type="button" class="btn" :disabled="assetsLoading" @click="loadMore">
        Load more
      </button>
      <span class="count">{{ assets.length }} of {{ total }}</span>
    </div>

    <AdminDialog
      :model-value="!!inUseTarget"
      title="Asset is in use"
      width="440"
      @update:model-value="inUseTarget = null"
    >
      <p class="text-[14px] leading-6 text-b-ink2">
        <strong class="font-medium text-b-ink break-words">{{ inUseShown?.original_name }}</strong>
        is used by:
      </p>
      <ul class="mt-2 list-disc space-y-1 pl-5 text-[14px]">
        <li v-for="t in inUseTutorials" :key="t.id">{{ t.title || 'Untitled' }}</li>
        <li v-for="place in inUsePlaces" :key="place">{{ place }}</li>
        <li v-if="!inUseTutorials.length && !inUsePlaces.length">a tutorial that was deleted</li>
      </ul>
      <template #actions>
        <button type="button" class="btn" @click="inUseTarget = null">Cancel</button>
        <button
          type="button"
          class="btn btn-danger"
          :disabled="deleting"
          @click="inUseTarget && moveToTrash(inUseTarget, true)"
        >
          {{ deleting ? 'Deleting…' : 'Delete anyway' }}
        </button>
      </template>
    </AdminDialog>

    <UploadQueue
      v-if="queueOpen && queueHasItems"
      :rows="uploadQueue"
      :uploading="uploading"
      @close="queueOpen = false"
      @clear-done="clearDoneRows"
      @cancel="cancelCurrentUpload"
      @remove="id => (uploadQueue = uploadQueue.filter(r => r.id !== id))"
    />

    <AssetDetailPanel
      v-if="detailAsset"
      :asset="detailAsset"
      :has-prev="detailHasPrev"
      :has-next="detailHasNext"
      @close="closeDetail"
      @prev="detailPrev"
      @next="detailNext"
      @patch="detailPatch"
      @delete="detailDelete"
      @add-tag="detailAddTag"
      @remove-tag="detailRemoveTag"
    />
  </AdminLayout>
</template>

<style scoped>
/* The page has a clear button of its own */
.search::-webkit-search-cancel-button {
  display: none;
}
.bulk-bar-enter-active {
  transition: opacity 0.15s ease-out;
}
.bulk-bar-enter-from {
  opacity: 0;
}
</style>
