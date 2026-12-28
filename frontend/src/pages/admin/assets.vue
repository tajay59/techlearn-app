<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["admin", "editor"] } }
</route>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import api from '@/composables/useApi'
import {
  useAssets,
  fmtSize,
  fmtAge,
  mediaUrl,
  type Asset,
  VIDEO_MAX_MB,
  IMAGE_MAX_MB,
} from '@/composables/useAssets'
import AssetDetailPanel from '@/components/admin/AssetDetailPanel.vue'
import AdminLayout from '@/components/admin/AdminLayout.vue'
import { useConfirm } from '@/composables/useConfirm'
import { apiErrorMessage, apiProblem, problemKind, uploadErrorMessage } from '@/utils/apiError'
import { inUseQuestion } from '@/utils/questions'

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
  upload: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>`,
  upload_file: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><polyline points="12 12 12 18"/><polyline points="9 15 12 12 15 15"/></svg>`,
  check_circle: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>`,
  error: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>`,
  delete: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/></svg>`,
  delete_forever: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/><line x1="10" y1="11" x2="14" y2="15"/><line x1="14" y1="11" x2="10" y2="15"/></svg>`,
  restore: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/></svg>`,
  refresh: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="23 4 23 10 17 10"/><polyline points="1 20 1 14 7 14"/><path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/></svg>`,
  edit: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>`,
  progress_activity: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-6.219-8.56"/></svg>`,
  expand_more: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"/></svg>`,
  link: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>`,
  search: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>`,
  close: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>`,
  sort_az: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18"/><path d="M7 12h10"/><path d="M10 18h4"/></svg>`,
  check_box: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><polyline points="9 12 11 14 15 10"/></svg>`,
  tag: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20.59 13.41l-7.17 7.17a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z"/><line x1="7" y1="7" x2="7.01" y2="7"/></svg>`,
  add: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>`,
}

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
const toast = ref<{ msg: string; type: 'ok' | 'err' } | null>(null)
const delTarget = ref<Asset | null>(null)
const deleting = ref(false)
const dragover = ref(false)
const fileInput = ref<HTMLInputElement | null>(null)

// ── Upload queue ───────────────────────────────────────────────────────────

type QueueStatus = 'pending' | 'uploading' | 'transcoding' | 'done' | 'error' | 'cancelled'

interface QueueRow {
  id: string // local uuid for v-for key
  file: File
  status: QueueStatus
  progress: number // 0-100 upload progress
  error?: string
  asset?: Asset
}

const uploadQueue = ref<QueueRow[]>([])
const queueRunning = ref(false)
const queueOpen = ref(false)

const uploading = computed(() =>
  uploadQueue.value.some(r => r.status === 'uploading' || r.status === 'transcoding'),
)
const queueHasItems = computed(() => uploadQueue.value.length > 0)

let _queueXhr: XMLHttpRequest | null = null

function queueRowId() {
  return Math.random().toString(36).slice(2)
}

function validateFile(file: File): string | null {
  const mb = file.size / (1024 * 1024)
  if (file.type.startsWith('video/') && mb > VIDEO_MAX_MB)
    return `Exceeds ${VIDEO_MAX_MB} MB video limit`
  if (file.type.startsWith('image/') && mb > IMAGE_MAX_MB)
    return `Exceeds ${IMAGE_MAX_MB} MB image limit`
  return null
}

function addToQueue(files: FileList | File[] | null) {
  if (!files || files.length === 0) return
  const arr = Array.from(files)
  for (const file of arr) {
    const err = validateFile(file)
    uploadQueue.value.push({
      id: queueRowId(),
      file,
      status: err ? 'error' : 'pending',
      progress: 0,
      error: err ?? undefined,
    })
  }
  queueOpen.value = true
  if (!queueRunning.value) processQueue()
}

async function processQueue() {
  queueRunning.value = true
  while (true) {
    const row = uploadQueue.value.find(r => r.status === 'pending')
    if (!row) break
    row.status = 'uploading'
    row.progress = 0

    try {
      const asset = await xhrUpload(row)
      row.asset = asset
      row.status = 'done'
      row.progress = 100
      // prepend to asset list live
      assets.value = [asset, ...assets.value.filter(a => a.id !== asset.id)]
      total.value += 1
      if (hasActiveTranscodes.value) startPoll()
    } catch (e: any) {
      if (e?.message === 'cancelled') {
        row.status = 'cancelled'
      } else {
        row.status = 'error'
        row.error = e?.message ?? 'Upload failed'
      }
    }
  }
  queueRunning.value = false
}

async function xhrUpload(row: QueueRow): Promise<Asset> {
  const token = await auth.freshToken()
  return new Promise((resolve, reject) => {
    const form = new FormData()
    form.append('file', row.file)

    const xhr = new XMLHttpRequest()
    _queueXhr = xhr
    xhr.open('POST', '/api/v1/assets')
    if (token) {
      xhr.setRequestHeader('Authorization', `Bearer ${token}`)
    }

    xhr.upload.onprogress = e => {
      if (e.lengthComputable) {
        row.progress = Math.round((e.loaded / e.total) * 100)
        if (row.progress === 100) row.status = 'transcoding'
      }
    }

    xhr.onload = async () => {
      _queueXhr = null
      if (xhr.status === 200 || xhr.status === 202) {
        try {
          const body = JSON.parse(xhr.responseText)
          const asset = await pollUntilAssetReady(body.asset_id)
          resolve(asset)
        } catch (e: any) {
          reject(e)
        }
      } else {
        reject(new Error(uploadErrorMessage(xhr.responseText) ?? `HTTP ${xhr.status}`))
      }
    }

    xhr.onerror = () => {
      _queueXhr = null
      reject(new Error('Network error'))
    }
    xhr.onabort = () => {
      _queueXhr = null
      reject(new Error('cancelled'))
    }
    xhr.send(form)
  })
}

async function pollUntilAssetReady(assetId: string): Promise<Asset> {
  const DONE = new Set(['n_a', 'ready', 'failed'])
  const MAX_MS = 5 * 60 * 1_000
  let delay = 1_000
  const start = Date.now()
  while (Date.now() - start < MAX_MS) {
    await new Promise(r => setTimeout(r, delay))
    delay = Math.min(delay * 2, 8_000)
    try {
      const res = await api.get(`/assets/${assetId}/status`)
      if (DONE.has(res.data.transcode_status)) {
        const full = await api.get(`/assets/${assetId}`)
        return full.data
      }
    } catch {
      /* retry */
    }
  }
  throw new Error('Transcode timed out')
}

function cancelCurrentUpload() {
  _queueXhr?.abort()
}

function clearDoneRows() {
  uploadQueue.value = uploadQueue.value.filter(
    r => r.status === 'pending' || r.status === 'uploading' || r.status === 'transcoding',
  )
}

// Step 14 — inline alt-text editing
const editingAlt = ref<string | null>(null) // asset id being edited
const altDraft = ref('')
const altSavedId = ref<string | null>(null)
let altSavedTimer: ReturnType<typeof setTimeout> | null = null

// Step 15 — retry state
const retryingId = ref<string | null>(null)

// Step 20 — in-use second-confirm
const inUseTutorials = ref<Array<{ id: string; title: string }>>([])
const inUsePlaces = ref<string[]>([]) // other places than tutorials: a shop product, a series
const inUseTarget = ref<Asset | null>(null)

// Step 21 — trash
const trashDelTarget = ref<Asset | null>(null)
const trashDeleting = ref(false)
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

function openDetail(asset: Asset) {
  detailAsset.value = asset
  // Refresh in background so ref_count, tags, etc. are authoritative
  api
    .get(`/assets/${asset.id}`)
    .then(res => {
      if (detailAsset.value?.id === asset.id) {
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
  await patchAsset(id, data)
  if (detailAsset.value?.id === id) {
    detailAsset.value = { ...detailAsset.value, ...data }
  }
}

async function detailAddTag(id: string, tag: string) {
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
  delTarget.value = asset
}

// Step 22 — storage quota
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
  toast.value = { msg, type }
  setTimeout(() => {
    toast.value = null
  }, 3000)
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

async function confirmDelete(force = false) {
  const target = force ? inUseTarget.value : delTarget.value
  if (!target) return
  deleting.value = true
  try {
    await api.delete(`/assets/${target.id}${force ? '?force=true' : ''}`)
    assets.value = assets.value.filter(a => a.id !== target.id)
    showToast('Asset moved to trash', 'ok')
    delTarget.value = null
    inUseTarget.value = null
    inUseTutorials.value = []
  } catch (err: any) {
    if (problemKind(err) === 'file-in-use') {
      const data = err.response.data
      inUseTutorials.value = data?.tutorials ?? []
      inUsePlaces.value = data?.places ?? []
      inUseTarget.value = target
      delTarget.value = null
    } else {
      showToast('Delete failed', 'err')
    }
  } finally {
    deleting.value = false
  }
}

// Step 21 — trash actions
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

async function confirmPermanentDelete() {
  if (!trashDelTarget.value) return
  trashDeleting.value = true
  try {
    await api.delete(`/assets/${trashDelTarget.value.id}/permanent`)
    trashAssets.value = trashAssets.value.filter(a => a.id !== trashDelTarget.value!.id)
    showToast('Asset permanently deleted', 'ok')
    trashDelTarget.value = null
  } catch {
    showToast('Delete failed', 'err')
  } finally {
    trashDeleting.value = false
  }
}

// ── Alt-text inline edit ───────────────────────────────────────────────────

function startAltEdit(asset: Asset) {
  editingAlt.value = asset.id
  altDraft.value = asset.alt_text ?? ''
}

async function commitAltEdit(asset: Asset) {
  if (editingAlt.value !== asset.id) return
  editingAlt.value = null
  if (altDraft.value === asset.alt_text) return
  await patchAsset(asset.id, { alt_text: altDraft.value })
  altSavedId.value = asset.id
  if (altSavedTimer) clearTimeout(altSavedTimer)
  altSavedTimer = setTimeout(() => {
    altSavedId.value = null
  }, 2000)
}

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

function typeLabel(asset: Asset): string {
  if (asset.asset_type === 'image') return 'IMG'
  if (asset.asset_type === 'video') return 'VID'
  if (asset.asset_type === 'pdf') return 'PDF'
  return asset.asset_type.toUpperCase()
}

interface Badge {
  label: string
  cls: string
  outline?: boolean
}

function transcodeBadge(asset: Asset): Badge | null {
  if (asset.asset_type === 'image') {
    if (asset.optimized_size_bytes)
      return { label: 'OPTIMISED', cls: 'text-green-600 border-green-400', outline: true }
    return null
  }
  if (asset.asset_type === 'pdf') return null
  // video
  switch (asset.transcode_status) {
    case 'processing':
      return { label: 'TRANSCODING', cls: 'text-blue-600 border-blue-400', outline: true }
    case 'pending':
      return { label: 'QUEUED', cls: 'text-amber-600 border-amber-400', outline: true }
    case 'ready':
      return { label: 'OPTIMISED', cls: 'text-green-600 border-green-400', outline: true }
    case 'failed':
      return { label: 'FAILED', cls: 'text-red-600 border-red-400', outline: true }
    default:
      return null
  }
}

function assetSubline(asset: Asset): string {
  if (asset.asset_type === 'image') {
    const dims =
      asset.image_width && asset.image_height ? ` · ${asset.image_width}×${asset.image_height}` : ''
    if (asset.optimized_size_bytes)
      return `${fmtSize(asset.size_bytes)} → ${fmtSize(asset.optimized_size_bytes)}${dims}`
    return `${fmtSize(asset.size_bytes)}${dims}`
  }
  if (asset.asset_type === 'video') {
    if (asset.transcode_status === 'failed') return asset.error_message ?? 'unsupported codec'
    if (asset.transcode_status === 'pending') return 'awaiting worker'
    return fmtSize(asset.size_bytes)
  }
  if (asset.asset_type === 'pdf') return fmtSize(asset.size_bytes)
  return ''
}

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
async function moveToTrash(ids: string[]): Promise<boolean> {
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
    if (!(await moveToTrash(ids))) return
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

// Clear selection on filter/search change
watch([typeFilter, searchQ, activeTag, purposeFilter], clearSelection)
</script>

<template>
  <AdminLayout>
    <!-- ── Main ─────────────────────────────────────────────────────────────── -->
    <div class="flex-1 flex flex-col min-w-0">
      <!-- Header -->
      <header class="h-14 bg-white border-b border-gray-200 flex items-center px-8 gap-3">
        <div class="flex-1">
          <p
            class="text-[10px] text-gray-400 uppercase tracking-widest font-medium leading-none mb-1"
          >
            Content / Assets
          </p>
          <h1 class="text-base font-semibold text-gray-900 leading-none">Asset library</h1>
        </div>

        <!-- Step 22: Storage quota bar -->
        <div v-if="quotaGb > 0" class="flex items-center gap-2 mr-1">
          <span class="text-xs text-gray-400 tabular-nums whitespace-nowrap"
            >{{ fmtSize(usageBytes) }} / {{ quotaGb }} GB</span
          >
          <div class="w-20 h-1.5 bg-gray-100 rounded-full overflow-hidden">
            <div
              class="h-full rounded-full transition-all duration-500"
              :class="
                usagePct >= 90 ? 'bg-red-500' : usagePct >= 70 ? 'bg-amber-500' : 'bg-blue-500'
              "
              :style="{ width: `${Math.min(usagePct, 100)}%` }"
            />
          </div>
        </div>

        <!-- View toggle -->
        <div class="flex items-center border border-gray-200 rounded-lg overflow-hidden">
          <button
            class="px-3 py-1.5 text-xs font-medium transition-colors"
            :class="
              viewMode === 'grid' ? 'bg-gray-900 text-white' : 'text-gray-500 hover:bg-gray-50'
            "
            @click="viewMode = 'grid'"
          >
            grid
          </button>
          <button
            class="px-3 py-1.5 text-xs font-medium transition-colors border-l border-gray-200"
            :class="
              viewMode === 'list' ? 'bg-gray-900 text-white' : 'text-gray-500 hover:bg-gray-50'
            "
            @click="viewMode = 'list'"
          >
            list
          </button>
        </div>

        <!-- Upload button -->
        <button
          class="relative flex items-center gap-1.5 px-4 py-2 rounded-lg text-sm font-medium bg-blue-600 hover:bg-blue-700 text-white transition-colors"
          @click="fileInput?.click()"
        >
          <span class="w-4 h-4 flex items-center" v-html="SVG.upload"></span>
          Upload
          <!-- active-upload badge -->
          <span
            v-if="uploading"
            class="absolute -top-1 -right-1 w-2.5 h-2.5 rounded-full bg-amber-400 border-2 border-white animate-pulse"
          ></span>
        </button>
        <!-- Queue toggle pill (only when queue has items) -->
        <button
          v-if="queueHasItems"
          class="flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium border transition-colors"
          :class="
            uploading
              ? 'border-amber-300 bg-amber-50 text-amber-700'
              : 'border-gray-200 bg-white text-gray-600 hover:border-gray-300'
          "
          @click="queueOpen = !queueOpen"
        >
          <span
            v-if="uploading"
            class="w-3.5 h-3.5 flex items-center animate-spin"
            v-html="SVG.progress_activity"
          ></span>
          <span v-else class="w-3.5 h-3.5 flex items-center" v-html="SVG.upload_file"></span>
          <span class="tabular-nums">{{
            uploadQueue.filter(
              r => r.status !== 'done' && r.status !== 'error' && r.status !== 'cancelled',
            ).length || uploadQueue.length
          }}</span>
        </button>
        <input
          ref="fileInput"
          type="file"
          multiple
          accept="image/*,video/*,application/pdf"
          class="hidden"
          @change="handleFiles(($event.target as HTMLInputElement).files)"
        />
      </header>

      <!-- Toast -->
      <Transition name="fade">
        <div
          v-if="toast"
          class="fixed top-5 right-5 z-50 flex items-center gap-2 px-4 py-3 rounded-xl shadow-lg text-sm font-medium"
          :class="toast.type === 'ok' ? 'bg-green-500 text-white' : 'bg-red-500 text-white'"
        >
          <span
            class="w-4 h-4 flex items-center"
            v-html="toast.type === 'ok' ? SVG.check_circle : SVG.error"
          ></span>
          {{ toast.msg }}
        </div>
      </Transition>

      <main class="flex-1 p-8 overflow-auto">
        <!-- ── Filter tabs ─────────────────────────────────────────────────── -->
        <div class="flex items-center gap-0 border-b border-gray-200">
          <button
            v-for="tab in ['all', 'image', 'video', 'pdf'] as const"
            :key="tab"
            class="flex items-center gap-1.5 px-4 py-2.5 text-sm font-medium transition-colors border-b-2 -mb-px"
            :class="
              typeFilter === tab
                ? 'border-gray-900 text-gray-900'
                : 'border-transparent text-gray-500 hover:text-gray-700'
            "
            @click="setTypeFilter(tab)"
          >
            <span class="uppercase text-xs font-semibold tracking-wide">{{
              tab === 'image' ? 'IMG' : tab === 'video' ? 'VID' : tab.toUpperCase()
            }}</span>
            <span class="text-xs text-gray-400 tabular-nums">{{ counts[tab] }}</span>
          </button>

          <!-- Trash tab -->
          <button
            class="flex items-center gap-1.5 px-4 py-2.5 text-sm font-medium transition-colors border-b-2 -mb-px ml-auto"
            :class="
              typeFilter === 'trash'
                ? 'border-red-500 text-red-600'
                : 'border-transparent text-gray-400 hover:text-gray-600'
            "
            @click="setTypeFilter('trash')"
          >
            <span class="w-3.5 h-3.5 flex items-center" v-html="SVG.delete"></span>
            <span class="text-xs font-semibold tracking-wide">Trash</span>
          </button>
        </div>

        <!-- ── Search + sort toolbar ──────────────────────────────────────── -->
        <div v-if="typeFilter !== 'trash'" class="flex items-center gap-2 mt-3 mb-4">
          <!-- Search -->
          <div class="relative flex-1 max-w-sm">
            <span
              class="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 flex items-center text-gray-400 pointer-events-none"
              v-html="SVG.search"
            ></span>
            <input
              :value="searchQ"
              type="search"
              placeholder="Search by name…"
              class="w-full pl-8 pr-7 py-1.5 text-sm border border-gray-200 rounded-lg outline-none focus:border-blue-400 focus:ring-1 focus:ring-blue-200 bg-white transition-colors"
              @input="onSearchInput(($event.target as HTMLInputElement).value)"
              @keydown.escape.prevent="
                event => {
                  onSearchInput('')
                  ;(event.target as HTMLInputElement).value = ''
                }
              "
            />
            <button
              v-if="searchQ"
              class="absolute right-2 top-1/2 -translate-y-1/2 w-3.5 h-3.5 flex items-center text-gray-400 hover:text-gray-600 transition-colors"
              @click="
                () => {
                  onSearchInput('')
                  ;($refs.searchInput as HTMLInputElement)?.focus()
                }
              "
            >
              <span v-html="SVG.close"></span>
            </button>
          </div>

          <!-- Sort -->
          <div class="relative">
            <span
              class="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 flex items-center text-gray-400 pointer-events-none"
              v-html="SVG.sort_az"
            ></span>
            <select
              v-model="sortBy"
              class="pl-8 pr-8 py-1.5 text-sm border border-gray-200 rounded-lg outline-none focus:border-blue-400 focus:ring-1 focus:ring-blue-200 bg-white appearance-none cursor-pointer transition-colors text-gray-700"
            >
              <option v-for="opt in SORT_OPTS" :key="opt.value" :value="opt.value">
                {{ opt.label }}
              </option>
            </select>
            <span
              class="absolute right-2 top-1/2 -translate-y-1/2 w-3.5 h-3.5 flex items-center text-gray-400 pointer-events-none"
              v-html="SVG.expand_more"
            ></span>
          </div>

          <!-- Purpose -->
          <div class="relative">
            <select
              v-model="purposeFilter"
              class="pl-3 pr-8 py-1.5 text-sm border border-gray-200 rounded-lg outline-none focus:border-blue-400 focus:ring-1 focus:ring-blue-200 bg-white appearance-none cursor-pointer transition-colors text-gray-700"
            >
              <option v-for="opt in PURPOSE_OPTS" :key="String(opt.value)" :value="opt.value">
                {{ opt.label }}
              </option>
            </select>
            <span
              class="absolute right-2 top-1/2 -translate-y-1/2 w-3.5 h-3.5 flex items-center text-gray-400 pointer-events-none"
              v-html="SVG.expand_more"
            ></span>
          </div>

          <!-- Result count -->
          <span class="text-xs text-gray-400 ml-1 tabular-nums">
            <template v-if="searchQ || purposeFilter"
              >{{ total }} result{{ total !== 1 ? 's' : '' }}</template
            >
          </span>
        </div>
        <div v-else class="mt-3 mb-4"></div>

        <!-- ── Tag filter pills ───────────────────────────────────────────── -->
        <div
          v-if="typeFilter !== 'trash' && allTags.length > 0"
          class="flex flex-wrap items-center gap-1.5 mb-4"
        >
          <span class="text-[10px] font-semibold text-gray-400 uppercase tracking-widest mr-1"
            >Tags</span
          >
          <button
            class="inline-flex items-center px-2.5 py-0.5 rounded-full text-[10px] font-medium border transition-colors"
            :class="
              activeTag === null
                ? 'bg-gray-900 text-white border-gray-900'
                : 'bg-white text-gray-500 border-gray-200 hover:border-gray-400 hover:text-gray-700'
            "
            @click="setActiveTag(null)"
          >
            All
          </button>
          <button
            v-for="tag in allTags"
            :key="tag"
            class="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[10px] font-medium border transition-colors"
            :class="
              activeTag === tag
                ? 'bg-blue-600 text-white border-blue-600'
                : 'bg-white text-gray-500 border-gray-200 hover:border-blue-400 hover:text-blue-600'
            "
            @click="setActiveTag(activeTag === tag ? null : tag)"
          >
            <svg
              xmlns="http://www.w3.org/2000/svg"
              width="10"
              height="10"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2.5"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <path
                d="M20.59 13.41l-7.17 7.17a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z"
              />
              <line x1="7" y1="7" x2="7.01" y2="7" />
            </svg>
            {{ tag }}
          </button>
        </div>

        <!-- ── Drop zone ───────────────────────────────────────────────────── -->
        <div
          class="mb-6 rounded-2xl border border-dashed transition-colors flex items-center gap-4 px-5 py-4"
          :class="
            dragover
              ? 'border-blue-400 bg-blue-50'
              : uploading
                ? 'border-blue-200 bg-blue-50/50'
                : 'border-gray-200 bg-white'
          "
          @dragover.prevent="dragover = true"
          @dragleave="dragover = false"
          @drop.prevent="onDrop"
          @click="fileInput?.click()"
          style="cursor: pointer"
        >
          <div
            class="w-10 h-10 rounded-xl flex items-center justify-center shrink-0 transition-colors"
            :class="dragover ? 'bg-blue-100' : 'bg-gray-100'"
          >
            <span
              class="w-5 h-5 flex items-center"
              :class="dragover ? 'text-blue-500' : 'text-gray-400'"
              v-html="SVG.upload_file"
            ></span>
          </div>
          <div class="flex-1 min-w-0">
            <p class="text-sm font-medium text-gray-700">Drop files or click to upload</p>
            <p class="text-xs text-gray-400 mt-0.5">
              IMG → WebP + srcset · VID → 480p / 720p / 1080p via FFmpeg · 2 GB max
            </p>
          </div>
          <span class="text-xs text-gray-400 shrink-0">{{ workerLabel }}</span>
        </div>

        <!-- ── Bulk action bar (non-trash) ─────────────────────────────────── -->
        <Transition name="bulk-bar">
          <div
            v-if="selectionActive && typeFilter !== 'trash'"
            class="flex items-center gap-2 mb-4 px-4 py-2.5 bg-gray-900 rounded-xl text-white"
          >
            <!-- select-all checkbox -->
            <button
              class="shrink-0 w-4 h-4 flex items-center text-white opacity-80 hover:opacity-100 transition-opacity"
              :title="allSelected ? 'Deselect all' : 'Select all'"
              @click="toggleSelectAll"
            >
              <span v-html="allSelected ? SVG.check_box : SVG.check_box" class="opacity-60"></span>
            </button>
            <span class="text-sm font-medium tabular-nums">{{ selectedCount }} selected</span>
            <div class="flex-1"></div>

            <!-- Bulk tag popover trigger -->
            <div class="relative">
              <button
                class="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-white/10 hover:bg-white/20 transition-colors"
                @click="bulkTagOpen = !bulkTagOpen"
              >
                <span class="w-3.5 h-3.5 flex items-center" v-html="SVG.tag"></span>
                Add tag
              </button>
              <div
                v-if="bulkTagOpen"
                class="absolute right-0 top-full mt-1.5 w-52 bg-white rounded-xl shadow-lg border border-gray-200 p-3 z-30"
                @click.stop
              >
                <p class="text-[10px] font-semibold text-gray-400 uppercase tracking-widest mb-2">
                  Tag {{ selectedCount }} asset{{ selectedCount !== 1 ? 's' : '' }}
                </p>
                <div class="flex items-center gap-1.5">
                  <input
                    v-model="bulkTagInput"
                    type="text"
                    placeholder="e.g. hero-image"
                    maxlength="64"
                    class="flex-1 text-xs border border-gray-200 rounded-lg px-2.5 py-1.5 outline-none focus:border-blue-400 focus:ring-1 focus:ring-blue-200 text-gray-800"
                    @keydown.enter.prevent="bulkAddTag"
                    @keydown.escape.prevent="bulkTagOpen = false"
                  />
                  <button
                    class="shrink-0 flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium bg-blue-600 hover:bg-blue-700 text-white transition-colors disabled:opacity-50"
                    :disabled="!bulkTagInput.trim() || bulkActioning"
                    @click="bulkAddTag"
                  >
                    <span
                      v-if="bulkActioning"
                      class="w-3 h-3 flex items-center animate-spin"
                      v-html="SVG.progress_activity"
                    ></span>
                    <span v-else class="w-3 h-3 flex items-center" v-html="SVG.add"></span>
                  </button>
                </div>
              </div>
            </div>

            <!-- Bulk delete -->
            <button
              class="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-red-500/80 hover:bg-red-500 transition-colors disabled:opacity-50"
              :disabled="bulkActioning"
              @click="bulkDelete"
            >
              <span
                v-if="bulkActioning"
                class="w-3.5 h-3.5 flex items-center animate-spin"
                v-html="SVG.progress_activity"
              ></span>
              <span v-else class="w-3.5 h-3.5 flex items-center" v-html="SVG.delete"></span>
              Delete
            </button>

            <!-- Clear selection -->
            <button
              class="p-1.5 text-white/60 hover:text-white transition-colors"
              title="Clear selection"
              @click="clearSelection"
            >
              <span class="w-3.5 h-3.5 flex items-center" v-html="SVG.close"></span>
            </button>
          </div>
        </Transition>

        <!-- Bulk action bar (trash) -->
        <Transition name="bulk-bar">
          <div
            v-if="selectionActive && typeFilter === 'trash'"
            class="flex items-center gap-2 mb-4 px-4 py-2.5 bg-gray-900 rounded-xl text-white"
          >
            <span class="text-sm font-medium tabular-nums">{{ selectedCount }} selected</span>
            <div class="flex-1"></div>
            <button
              class="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-white/10 hover:bg-white/20 transition-colors disabled:opacity-50"
              :disabled="bulkActioning"
              @click="bulkRestore"
            >
              <span
                v-if="bulkActioning"
                class="w-3.5 h-3.5 flex items-center animate-spin"
                v-html="SVG.progress_activity"
              ></span>
              <span v-else class="w-3.5 h-3.5 flex items-center" v-html="SVG.restore"></span>
              Restore
            </button>
            <button
              class="p-1.5 text-white/60 hover:text-white transition-colors"
              @click="clearSelection"
            >
              <span class="w-3.5 h-3.5 flex items-center" v-html="SVG.close"></span>
            </button>
          </div>
        </Transition>

        <!-- ── Loading ─────────────────────────────────────────────────────── -->
        <div v-if="loading" class="flex items-center justify-center py-20">
          <span
            class="w-8 h-8 flex items-center text-gray-300 animate-spin"
            v-html="SVG.progress_activity"
          ></span>
        </div>

        <!-- ── Empty ───────────────────────────────────────────────────────── -->
        <div
          v-else-if="typeFilter !== 'trash' && filtered.length === 0"
          class="bg-white rounded-2xl border border-gray-200 py-16 text-center"
        >
          <span
            class="w-10 h-10 flex items-center text-gray-200 mx-auto mb-3"
            v-html="searchQ || activeTag ? SVG.search : SVG.perm_media"
          ></span>
          <template v-if="searchQ">
            <p class="text-sm font-medium text-gray-500">No results for "{{ searchQ }}"</p>
            <p class="text-xs text-gray-400 mt-1">
              Try a different search term or clear the filter.
            </p>
          </template>
          <template v-else-if="activeTag">
            <p class="text-sm font-medium text-gray-500">No assets tagged "{{ activeTag }}"</p>
            <button
              class="text-xs text-blue-500 hover:text-blue-700 mt-1 transition-colors"
              @click="setActiveTag(null)"
            >
              Clear tag filter
            </button>
          </template>
          <template v-else-if="typeFilter !== 'all'">
            <p class="text-sm text-gray-400">
              No
              {{ typeFilter === 'image' ? 'images' : typeFilter === 'video' ? 'videos' : 'PDFs' }}
              yet.
            </p>
          </template>
          <template v-else>
            <p class="text-sm text-gray-400">No assets yet — upload one above.</p>
          </template>
        </div>

        <!-- ── Step 21: Trash view ──────────────────────────────────────────── -->
        <div v-else-if="typeFilter === 'trash'">
          <div
            v-if="trashAssets.length === 0"
            class="bg-white rounded-2xl border border-gray-200 py-16 text-center"
          >
            <span class="w-10 h-10 flex items-center text-gray-200 mb-3" v-html="SVG.delete"></span>
            <p class="text-sm text-gray-400">Trash is empty.</p>
          </div>
          <div v-else class="bg-white rounded-2xl border border-gray-200 overflow-hidden">
            <div
              class="px-5 py-3 bg-amber-50 border-b border-amber-100 text-xs text-amber-700 font-medium"
            >
              Assets in trash are automatically purged after 7 days.
            </div>
            <table class="w-full text-sm">
              <thead>
                <tr class="border-b border-gray-100 bg-gray-50/60">
                  <th class="pl-4 pr-2 py-3 w-8">
                    <button
                      class="w-4 h-4 flex items-center text-gray-400 hover:text-blue-600 transition-colors"
                      @click="
                        selectedIds.size === trashAssets.length
                          ? clearSelection()
                          : (selectedIds = new Set(trashAssets.map(a => a.id)))
                      "
                    >
                      <span v-html="SVG.check_box"></span>
                    </button>
                  </th>
                  <th
                    class="px-5 py-3 text-left text-[10px] font-semibold text-gray-400 uppercase tracking-widest"
                  >
                    File
                  </th>
                  <th
                    class="px-4 py-3 text-left text-[10px] font-semibold text-gray-400 uppercase tracking-widest"
                  >
                    Type
                  </th>
                  <th
                    class="px-4 py-3 text-right text-[10px] font-semibold text-gray-400 uppercase tracking-widest"
                  >
                    Deleted
                  </th>
                  <th class="px-4 py-3 w-36"></th>
                </tr>
              </thead>
              <tbody class="divide-y divide-gray-50">
                <tr
                  v-for="asset in trashAssets"
                  :key="asset.id"
                  class="hover:bg-gray-50/60 transition-colors"
                  :class="selectedIds.has(asset.id) ? 'bg-blue-50/60' : ''"
                >
                  <td class="pl-4 pr-2 py-3">
                    <button
                      class="w-4 h-4 flex items-center transition-colors"
                      :class="
                        selectedIds.has(asset.id)
                          ? 'text-blue-600'
                          : 'text-gray-300 hover:text-blue-500'
                      "
                      @click.stop="toggleSelect(asset.id)"
                    >
                      <span v-html="SVG.check_box"></span>
                    </button>
                  </td>
                  <td class="px-5 py-3">
                    <span
                      class="text-sm font-medium text-gray-600 truncate block max-w-xs"
                      :title="asset.original_name"
                      >{{ asset.original_name }}</span
                    >
                    <span class="text-xs text-gray-400">{{ fmtSize(asset.size_bytes) }}</span>
                  </td>
                  <td class="px-4 py-3">
                    <span class="text-[10px] font-bold text-gray-400 tracking-widest">{{
                      typeLabel(asset)
                    }}</span>
                  </td>
                  <td class="px-4 py-3 text-right text-xs text-gray-400">
                    {{ fmtAge((asset as any).deleted_at) }}
                  </td>
                  <td class="px-4 py-3 text-right">
                    <div class="flex items-center justify-end gap-2">
                      <button
                        class="flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs font-medium border border-gray-200 bg-white hover:border-blue-300 hover:text-blue-600 transition-colors"
                        :disabled="restoring === asset.id"
                        @click="onRestore(asset)"
                      >
                        <span class="w-3 h-3 flex items-center" v-html="SVG.restore"></span>
                        {{ restoring === asset.id ? '…' : 'Restore' }}
                      </button>
                      <button
                        class="p-1 text-gray-400 hover:text-red-500 transition-colors"
                        title="Permanently delete"
                        @click="trashDelTarget = asset"
                      >
                        <span class="w-4 h-4 flex items-center" v-html="SVG.delete_forever"></span>
                      </button>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <!-- ── Grid view ───────────────────────────────────────────────────── -->
        <div
          v-else-if="viewMode === 'grid'"
          class="grid grid-cols-2 lg:grid-cols-3 xl:grid-cols-3 gap-4"
        >
          <div
            v-for="asset in filtered"
            :key="asset.id"
            class="bg-white rounded-2xl border overflow-hidden group hover:shadow-sm transition-all"
            :class="
              selectedIds.has(asset.id)
                ? 'border-blue-400 ring-2 ring-blue-200'
                : 'border-gray-200 hover:border-gray-300'
            "
          >
            <!-- Preview -->
            <div
              class="relative bg-gray-100 aspect-[4/3] overflow-hidden flex items-center justify-center"
            >
              <!-- Crosshatch placeholder pattern -->
              <svg
                class="absolute inset-0 w-full h-full opacity-[0.07]"
                xmlns="http://www.w3.org/2000/svg"
              >
                <defs>
                  <pattern
                    id="hatch"
                    width="12"
                    height="12"
                    patternUnits="userSpaceOnUse"
                    patternTransform="rotate(45)"
                  >
                    <line x1="0" y1="0" x2="0" y2="12" stroke="#000" stroke-width="1" />
                  </pattern>
                </defs>
                <rect width="100%" height="100%" fill="url(#hatch)" />
              </svg>

              <!-- Type label top-left -->
              <span
                class="absolute top-3 left-3 text-[10px] font-bold text-gray-400 tracking-widest z-10"
                >{{ typeLabel(asset) }}</span
              >

              <!-- Status badge top-right -->
              <template v-if="transcodeBadge(asset)">
                <span
                  class="absolute top-3 right-3 z-10 text-[10px] font-semibold px-2 py-0.5 rounded border bg-white/90"
                  :class="transcodeBadge(asset)!.cls"
                  >{{ transcodeBadge(asset)!.label }}</span
                >
              </template>

              <!-- Image preview (all images — optimised or original) -->
              <img
                v-if="asset.asset_type === 'image'"
                :src="mediaUrl(asset.id, 'thumbnail')"
                :alt="asset.alt_text || asset.original_name"
                class="absolute inset-0 w-full h-full object-cover"
                loading="lazy"
                @error="($event.target as HTMLImageElement).src = mediaUrl(asset.id)"
              />

              <!-- Video poster frame (server-extracted static thumbnail) -->
              <img
                v-else-if="asset.asset_type === 'video' && asset.thumbnail_path"
                :src="mediaUrl(asset.id, 'thumbnail')"
                :alt="asset.original_name"
                class="absolute inset-0 w-full h-full object-cover"
                loading="lazy"
                @error="($event.target as HTMLImageElement).style.display = 'none'"
              />

              <!-- Video play-icon placeholder (no poster or poster failed) -->
              <svg
                v-else-if="asset.asset_type === 'video'"
                xmlns="http://www.w3.org/2000/svg"
                class="w-10 h-10 text-gray-300"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.5"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <circle cx="12" cy="12" r="10" />
                <polygon points="10 8 16 12 10 16 10 8" fill="currentColor" stroke="none" />
              </svg>

              <!-- PDF thumbnail (server-extracted first-page preview) -->
              <img
                v-else-if="asset.asset_type === 'pdf' && asset.thumbnail_path"
                :src="mediaUrl(asset.id, 'thumbnail')"
                :alt="asset.original_name"
                class="absolute inset-0 w-full h-full object-cover"
                loading="lazy"
                @error="($event.target as HTMLImageElement).style.display = 'none'"
              />

              <!-- PDF icon placeholder (no thumbnail or thumbnail failed) -->
              <svg
                v-else-if="asset.asset_type === 'pdf'"
                xmlns="http://www.w3.org/2000/svg"
                class="w-10 h-10 text-gray-300"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.5"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                <polyline points="14 2 14 8 20 8" />
                <line x1="16" y1="13" x2="8" y2="13" />
                <line x1="16" y1="17" x2="8" y2="17" />
              </svg>

              <!-- Transcode progress bar + % label (video processing) -->
              <div
                v-if="asset.transcode_status === 'processing'"
                class="absolute bottom-0 left-0 right-0 z-10"
              >
                <div class="flex items-center justify-between px-2 pb-0.5">
                  <span class="text-[9px] font-semibold text-white/90 drop-shadow">
                    {{ asset.transcode_codec ?? 'h264' }}
                  </span>
                  <span class="text-[9px] font-semibold text-white/90 tabular-nums drop-shadow">
                    {{ asset.transcode_progress ?? 0 }}%
                  </span>
                </div>
                <div class="h-1 bg-black/20">
                  <div
                    class="h-full bg-blue-400 transition-all duration-500"
                    :style="{ width: `${asset.transcode_progress ?? 0}%` }"
                  />
                </div>
              </div>

              <!-- Checkbox (always shown when selection active, else hover-only) -->
              <div
                class="absolute top-2 left-2 z-20 transition-opacity"
                :class="
                  selectedIds.has(asset.id) || selectionActive
                    ? 'opacity-100'
                    : 'opacity-0 group-hover:opacity-100'
                "
                @click.stop="toggleSelect(asset.id)"
              >
                <div
                  class="w-5 h-5 rounded flex items-center justify-center transition-colors cursor-pointer"
                  :class="
                    selectedIds.has(asset.id)
                      ? 'bg-blue-600 text-white'
                      : 'bg-white/90 text-gray-400 hover:text-blue-600'
                  "
                >
                  <span class="w-3.5 h-3.5 flex items-center" v-html="SVG.check_box"></span>
                </div>
              </div>

              <!-- Hover overlay: view + retry + delete -->
              <div
                class="absolute inset-0 bg-black/40 opacity-0 group-hover:opacity-100 transition-opacity flex items-end justify-end gap-1.5 p-2 z-20"
              >
                <button
                  class="p-1.5 bg-white rounded-lg text-gray-700 hover:bg-gray-100 transition-colors"
                  title="View details"
                  @click.stop="openDetail(asset)"
                >
                  <svg
                    xmlns="http://www.w3.org/2000/svg"
                    width="16"
                    height="16"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="2"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    class="w-4 h-4"
                  >
                    <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
                    <circle cx="12" cy="12" r="3" />
                  </svg>
                </button>
                <button
                  v-if="asset.asset_type === 'video' && asset.transcode_status === 'failed'"
                  class="p-1.5 bg-white rounded-lg text-blue-600 hover:bg-blue-50 transition-colors"
                  :title="retryingId === asset.id ? 'Retrying…' : 'Retry transcode'"
                  :disabled="retryingId === asset.id"
                  @click.stop="onRetry(asset)"
                >
                  <span class="w-4 h-4 flex items-center" v-html="SVG.refresh"></span>
                </button>
                <button
                  class="p-1.5 bg-white rounded-lg text-red-500 hover:bg-red-50 transition-colors"
                  title="Delete"
                  @click.stop="delTarget = asset"
                >
                  <span class="w-4 h-4 flex items-center" v-html="SVG.delete"></span>
                </button>
              </div>
            </div>

            <!-- Info -->
            <div class="px-3.5 py-3">
              <div class="flex items-start justify-between gap-2">
                <p
                  class="text-xs font-medium text-gray-800 truncate leading-snug"
                  :title="asset.original_name"
                >
                  {{ asset.original_name }}
                </p>
                <span class="text-[10px] text-gray-400 shrink-0 tabular-nums">{{
                  fmtAge(asset.uploaded_at)
                }}</span>
              </div>
              <div class="flex items-center gap-1.5 mt-0.5">
                <p class="text-[11px] text-gray-400 truncate flex-1">{{ assetSubline(asset) }}</p>
                <span
                  v-if="asset.ref_count"
                  class="shrink-0 text-[9px] font-semibold px-1.5 py-0.5 rounded bg-blue-50 text-blue-500 border border-blue-100 tabular-nums"
                  :title="`Used in ${asset.ref_count} tutorial${asset.ref_count !== 1 ? 's' : ''}`"
                  >{{ asset.ref_count }}×</span
                >
                <span
                  v-if="asset.purpose && asset.purpose !== 'general'"
                  class="shrink-0 text-[9px] font-semibold px-1.5 py-0.5 rounded border tabular-nums"
                  :class="
                    asset.purpose === 'product'
                      ? 'bg-amber-50 text-amber-600 border-amber-100'
                      : 'bg-purple-50 text-purple-600 border-purple-100'
                  "
                  >{{ asset.purpose }}</span
                >
              </div>
              <!-- Alt-text inline edit (images only) -->
              <div v-if="asset.asset_type === 'image'" class="mt-1.5" @click.stop>
                <input
                  v-if="editingAlt === asset.id"
                  :value="altDraft"
                  class="w-full text-[10px] border border-blue-300 rounded px-1.5 py-0.5 outline-none bg-white"
                  placeholder="Alt text…"
                  maxlength="500"
                  @input="altDraft = ($event.target as HTMLInputElement).value"
                  @blur="commitAltEdit(asset)"
                  @keydown.enter.prevent="commitAltEdit(asset)"
                  @keydown.escape.prevent="editingAlt = null"
                />
                <button
                  v-else
                  class="flex items-center gap-1 text-[10px] text-gray-400 hover:text-blue-600 transition-colors max-w-full"
                  title="Edit alt text"
                  @click.stop="startAltEdit(asset)"
                >
                  <span class="w-3 h-3 flex items-center" v-html="SVG.edit"></span>
                  <span class="truncate">{{ asset.alt_text || 'Add alt text' }}</span>
                  <span v-if="altSavedId === asset.id" class="text-green-500 shrink-0">✓</span>
                </button>
              </div>
            </div>
          </div>
        </div>

        <!-- ── List view ───────────────────────────────────────────────────── -->
        <div v-else class="bg-white rounded-2xl border border-gray-200 overflow-hidden">
          <table class="w-full text-sm">
            <thead>
              <tr class="border-b border-gray-100 bg-gray-50/60">
                <th class="pl-4 pr-2 py-3 w-8">
                  <button
                    class="w-4 h-4 flex items-center text-gray-400 hover:text-blue-600 transition-colors"
                    :title="allSelected ? 'Deselect all' : 'Select all'"
                    @click="toggleSelectAll"
                  >
                    <span v-html="SVG.check_box"></span>
                  </button>
                </th>
                <th
                  class="px-5 py-3 text-left text-[10px] font-semibold text-gray-400 uppercase tracking-widest"
                >
                  File
                </th>
                <th
                  class="px-4 py-3 text-left text-[10px] font-semibold text-gray-400 uppercase tracking-widest"
                >
                  Type
                </th>
                <th
                  class="px-4 py-3 text-left text-[10px] font-semibold text-gray-400 uppercase tracking-widest"
                >
                  Status
                </th>
                <th
                  class="px-4 py-3 text-center text-[10px] font-semibold text-gray-400 uppercase tracking-widest hidden lg:table-cell"
                >
                  Used
                </th>
                <th
                  class="px-4 py-3 text-right text-[10px] font-semibold text-gray-400 uppercase tracking-widest"
                >
                  Size
                </th>
                <th
                  class="px-4 py-3 text-right text-[10px] font-semibold text-gray-400 uppercase tracking-widest"
                >
                  Uploaded
                </th>
                <th
                  class="px-4 py-3 text-left text-[10px] font-semibold text-gray-400 uppercase tracking-widest hidden xl:table-cell"
                >
                  Alt text
                </th>
                <th class="px-4 py-3 w-20"></th>
              </tr>
            </thead>
            <tbody class="divide-y divide-gray-50">
              <tr
                v-for="asset in filtered"
                :key="asset.id"
                class="hover:bg-gray-50/60 transition-colors"
                :class="selectedIds.has(asset.id) ? 'bg-blue-50/60' : ''"
              >
                <td class="pl-4 pr-2 py-3">
                  <button
                    class="w-4 h-4 flex items-center transition-colors"
                    :class="
                      selectedIds.has(asset.id)
                        ? 'text-blue-600'
                        : 'text-gray-300 hover:text-blue-500'
                    "
                    @click.stop="toggleSelect(asset.id)"
                  >
                    <span v-html="SVG.check_box"></span>
                  </button>
                </td>
                <td class="px-5 py-3">
                  <span
                    class="text-sm font-medium text-gray-800 truncate block max-w-xs"
                    :title="asset.original_name"
                  >
                    {{ asset.original_name }}
                  </span>
                  <span v-if="assetSubline(asset)" class="text-xs text-gray-400">{{
                    assetSubline(asset)
                  }}</span>
                </td>
                <td class="px-4 py-3">
                  <span class="text-[10px] font-bold text-gray-500 tracking-widest">{{
                    typeLabel(asset)
                  }}</span>
                </td>
                <td class="px-4 py-3">
                  <span
                    v-if="transcodeBadge(asset)"
                    class="text-[10px] font-semibold px-2 py-0.5 rounded border"
                    :class="transcodeBadge(asset)!.cls"
                    >{{ transcodeBadge(asset)!.label }}</span
                  >
                  <span v-else class="text-xs text-gray-300">—</span>
                </td>
                <td class="px-4 py-3 text-center hidden lg:table-cell">
                  <div class="flex items-center justify-center gap-1">
                    <span
                      v-if="asset.ref_count"
                      class="inline-flex items-center text-[9px] font-semibold px-1.5 py-0.5 rounded bg-blue-50 text-blue-500 border border-blue-100 tabular-nums"
                      :title="`Used in ${asset.ref_count} tutorial${asset.ref_count !== 1 ? 's' : ''}`"
                      >{{ asset.ref_count }}×</span
                    >
                    <span
                      v-if="asset.purpose && asset.purpose !== 'general'"
                      class="inline-flex items-center text-[9px] font-semibold px-1.5 py-0.5 rounded border"
                      :class="
                        asset.purpose === 'product'
                          ? 'bg-amber-50 text-amber-600 border-amber-100'
                          : 'bg-purple-50 text-purple-600 border-purple-100'
                      "
                      >{{ asset.purpose }}</span
                    >
                    <span
                      v-if="!asset.ref_count && (!asset.purpose || asset.purpose === 'general')"
                      class="text-xs text-gray-200"
                      >—</span
                    >
                  </div>
                </td>
                <td class="px-4 py-3 text-right text-xs text-gray-500 tabular-nums">
                  {{ fmtSize(asset.size_bytes) }}
                </td>
                <td class="px-4 py-3 text-right text-xs text-gray-400 tabular-nums">
                  {{ fmtAge(asset.uploaded_at) }}
                </td>
                <td class="px-4 py-3 hidden xl:table-cell" @click.stop>
                  <template v-if="asset.asset_type === 'image'">
                    <input
                      v-if="editingAlt === asset.id"
                      :value="altDraft"
                      class="text-xs border border-blue-300 rounded px-1.5 py-0.5 outline-none w-full max-w-[180px]"
                      placeholder="Alt text…"
                      maxlength="500"
                      @input="altDraft = ($event.target as HTMLInputElement).value"
                      @blur="commitAltEdit(asset)"
                      @keydown.enter.prevent="commitAltEdit(asset)"
                      @keydown.escape.prevent="editingAlt = null"
                    />
                    <button
                      v-else
                      class="text-xs text-gray-400 hover:text-blue-600 transition-colors truncate max-w-[180px] block text-left"
                      @click.stop="startAltEdit(asset)"
                    >
                      {{ asset.alt_text || '— add —' }}
                      <span v-if="altSavedId === asset.id" class="text-green-500">✓</span>
                    </button>
                  </template>
                  <span v-else class="text-xs text-gray-300">—</span>
                </td>
                <td class="px-4 py-3 text-right">
                  <div class="flex items-center justify-end gap-1">
                    <button
                      class="p-1 text-gray-400 hover:text-gray-700 transition-colors"
                      title="View details"
                      @click="openDetail(asset)"
                    >
                      <svg
                        xmlns="http://www.w3.org/2000/svg"
                        width="16"
                        height="16"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        stroke-width="2"
                        stroke-linecap="round"
                        stroke-linejoin="round"
                        class="w-4 h-4"
                      >
                        <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
                        <circle cx="12" cy="12" r="3" />
                      </svg>
                    </button>
                    <button
                      v-if="asset.asset_type === 'video' && asset.transcode_status === 'failed'"
                      class="p-1 text-gray-400 hover:text-blue-600 transition-colors"
                      :title="retryingId === asset.id ? 'Retrying…' : 'Retry transcode'"
                      :disabled="retryingId === asset.id"
                      @click="onRetry(asset)"
                    >
                      <span class="w-4 h-4 flex items-center" v-html="SVG.refresh"></span>
                    </button>
                    <button
                      class="p-1 text-gray-400 hover:text-red-500 transition-colors"
                      @click="delTarget = asset"
                    >
                      <span class="w-4 h-4 flex items-center" v-html="SVG.delete"></span>
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- ── Load more ────────────────────────────────────────────────────── -->
        <div v-if="hasMore" class="flex items-center justify-center gap-3 mt-6">
          <button
            class="flex items-center gap-2 px-5 py-2 rounded-lg text-sm font-medium border border-gray-200 bg-white hover:border-blue-300 hover:text-blue-600 transition-colors"
            :disabled="assetsLoading"
            @click="loadMore"
          >
            <span
              v-if="assetsLoading"
              class="w-4 h-4 flex items-center animate-spin"
              v-html="SVG.progress_activity"
            ></span>
            <span v-else class="w-4 h-4 flex items-center" v-html="SVG.expand_more"></span>
            Load more
          </button>
          <span class="text-xs text-gray-400">{{ assets.length }} of {{ total }}</span>
        </div>
      </main>
    </div>

    <!-- ── Delete confirm modal ─────────────────────────────────────────────── -->
    <Transition name="modal">
      <div
        v-if="delTarget"
        class="fixed inset-0 z-40 flex items-center justify-center bg-black/40"
        @click.self="delTarget = null"
      >
        <div class="bg-white rounded-2xl shadow-xl w-full max-w-sm mx-4 overflow-hidden">
          <div class="p-6">
            <div class="w-10 h-10 rounded-full bg-red-100 flex items-center justify-center mb-4">
              <span class="w-5 h-5 flex items-center text-red-500" v-html="SVG.delete"></span>
            </div>
            <h2 class="font-semibold text-gray-900 mb-1">Move to trash?</h2>
            <p class="text-sm text-gray-500">
              <strong class="text-gray-700">{{ delTarget.original_name }}</strong> will be moved to
              trash and permanently deleted after 7 days.
            </p>
          </div>
          <div class="px-6 pb-5 flex justify-end gap-2">
            <button
              class="px-4 py-2 rounded-lg text-sm text-gray-600 hover:bg-gray-100 transition-colors"
              @click="delTarget = null"
            >
              Cancel
            </button>
            <button
              :disabled="deleting"
              class="px-4 py-2 rounded-lg text-sm font-medium text-white transition-colors"
              :class="deleting ? 'bg-red-300 cursor-not-allowed' : 'bg-red-600 hover:bg-red-700'"
              @click="confirmDelete()"
            >
              {{ deleting ? 'Deleting…' : 'Move to trash' }}
            </button>
          </div>
        </div>
      </div>
    </Transition>

    <!-- ── Step 20: In-use second-confirm modal ──────────────────────────────── -->
    <Transition name="modal">
      <div
        v-if="inUseTarget"
        class="fixed inset-0 z-40 flex items-center justify-center bg-black/40"
        @click.self="
          () => {
            inUseTarget = null
            inUseTutorials = []
          }
        "
      >
        <div class="bg-white rounded-2xl shadow-xl w-full max-w-sm mx-4 overflow-hidden">
          <div class="p-6">
            <div class="w-10 h-10 rounded-full bg-amber-100 flex items-center justify-center mb-4">
              <span class="w-5 h-5 flex items-center text-amber-600" v-html="SVG.link"></span>
            </div>
            <h2 class="font-semibold text-gray-900 mb-1">Asset is in use</h2>
            <p class="text-sm text-gray-500 mb-2">
              <strong class="text-gray-700">{{ inUseTarget.original_name }}</strong> is used by:
            </p>
            <ul class="text-sm text-gray-600 pl-4 list-disc space-y-0.5">
              <li v-for="t in inUseTutorials" :key="t.id">{{ t.title || 'Untitled' }}</li>
              <li v-for="place in inUsePlaces" :key="place">{{ place }}</li>
              <li v-if="!inUseTutorials.length && !inUsePlaces.length">
                a tutorial that was deleted
              </li>
            </ul>
          </div>
          <div class="px-6 pb-5 flex justify-end gap-2">
            <button
              class="px-4 py-2 rounded-lg text-sm text-gray-600 hover:bg-gray-100 transition-colors"
              @click="
                () => {
                  inUseTarget = null
                  inUseTutorials = []
                }
              "
            >
              Cancel
            </button>
            <button
              :disabled="deleting"
              class="px-4 py-2 rounded-lg text-sm font-medium text-white transition-colors"
              :class="deleting ? 'bg-red-300 cursor-not-allowed' : 'bg-red-600 hover:bg-red-700'"
              @click="confirmDelete(true)"
            >
              {{ deleting ? 'Deleting…' : 'Delete anyway' }}
            </button>
          </div>
        </div>
      </div>
    </Transition>

    <!-- ── Upload queue panel ────────────────────────────────────────────────── -->
    <Transition name="queue-slide">
      <div
        v-if="queueOpen && queueHasItems"
        class="fixed bottom-5 right-5 z-40 w-80 bg-white rounded-2xl shadow-2xl border border-gray-200 flex flex-col overflow-hidden"
      >
        <!-- Panel header -->
        <div class="flex items-center gap-2 px-4 py-3 border-b border-gray-100">
          <span
            v-if="uploading"
            class="w-3.5 h-3.5 flex items-center text-blue-500 animate-spin"
            v-html="SVG.progress_activity"
          ></span>
          <span
            v-else
            class="w-3.5 h-3.5 flex items-center text-gray-400"
            v-html="SVG.upload_file"
          ></span>
          <p class="flex-1 text-xs font-semibold text-gray-700">
            {{ uploading ? 'Uploading…' : 'Upload queue' }}
          </p>
          <button
            v-if="
              !uploading &&
              uploadQueue.some(
                r => r.status === 'done' || r.status === 'error' || r.status === 'cancelled',
              )
            "
            class="text-[10px] text-gray-400 hover:text-gray-600 transition-colors"
            @click="clearDoneRows"
          >
            Clear done
          </button>
          <button
            class="p-0.5 text-gray-400 hover:text-gray-600 transition-colors"
            @click="queueOpen = false"
          >
            <span class="w-3.5 h-3.5 flex items-center" v-html="SVG.close"></span>
          </button>
        </div>

        <!-- Rows -->
        <div class="overflow-y-auto max-h-72 divide-y divide-gray-50">
          <div v-for="row in uploadQueue" :key="row.id" class="flex items-center gap-3 px-4 py-2.5">
            <!-- Status icon -->
            <span class="shrink-0 w-4 h-4 flex items-center">
              <span
                v-if="row.status === 'uploading' || row.status === 'transcoding'"
                class="w-4 h-4 flex items-center text-blue-500 animate-spin"
                v-html="SVG.progress_activity"
              ></span>
              <span
                v-else-if="row.status === 'done'"
                class="w-4 h-4 flex items-center text-green-500"
                v-html="SVG.check_circle"
              ></span>
              <span
                v-else-if="row.status === 'error'"
                class="w-4 h-4 flex items-center text-red-400"
                v-html="SVG.error"
              ></span>
              <span
                v-else-if="row.status === 'cancelled'"
                class="w-4 h-4 flex items-center text-gray-300"
                v-html="SVG.close"
              ></span>
              <span v-else class="w-3 h-3 rounded-full border-2 border-gray-300 shrink-0"></span>
            </span>

            <!-- Filename + progress -->
            <div class="flex-1 min-w-0">
              <p class="text-xs font-medium text-gray-700 truncate" :title="row.file.name">
                {{ row.file.name }}
              </p>
              <div
                v-if="row.status === 'uploading'"
                class="mt-1 h-1 bg-gray-100 rounded-full overflow-hidden"
              >
                <div
                  class="h-full bg-blue-500 transition-all duration-200 rounded-full"
                  :style="{ width: `${row.progress}%` }"
                />
              </div>
              <div
                v-else-if="row.status === 'transcoding'"
                class="mt-1 h-1 bg-gray-100 rounded-full overflow-hidden"
              >
                <div class="h-full bg-amber-400 rounded-full animate-pulse w-full" />
              </div>
              <p
                v-else-if="row.status === 'error'"
                class="text-[10px] text-red-400 truncate mt-0.5"
              >
                {{ row.error }}
              </p>
              <p v-else-if="row.status === 'done'" class="text-[10px] text-green-500 mt-0.5">
                Done · {{ fmtSize(row.file.size) }}
              </p>
              <p v-else class="text-[10px] text-gray-400 mt-0.5">{{ fmtSize(row.file.size) }}</p>
            </div>

            <!-- Cancel / remove action -->
            <button
              v-if="row.status === 'uploading' || row.status === 'transcoding'"
              class="shrink-0 p-0.5 text-gray-300 hover:text-red-400 transition-colors"
              title="Cancel"
              @click="cancelCurrentUpload"
            >
              <span class="w-3.5 h-3.5 flex items-center" v-html="SVG.close"></span>
            </button>
            <button
              v-else
              class="shrink-0 p-0.5 text-gray-300 hover:text-gray-500 transition-colors"
              title="Remove"
              @click="uploadQueue = uploadQueue.filter(r => r.id !== row.id)"
            >
              <span class="w-3.5 h-3.5 flex items-center" v-html="SVG.close"></span>
            </button>
          </div>
        </div>
      </div>
    </Transition>

    <!-- ── Asset detail panel (lightbox) ────────────────────────────────────── -->
    <Transition name="fade">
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
    </Transition>

    <!-- ── Step 21: Permanent delete confirm modal ───────────────────────────── -->
    <Transition name="modal">
      <div
        v-if="trashDelTarget"
        class="fixed inset-0 z-40 flex items-center justify-center bg-black/40"
        @click.self="trashDelTarget = null"
      >
        <div class="bg-white rounded-2xl shadow-xl w-full max-w-sm mx-4 overflow-hidden">
          <div class="p-6">
            <div class="w-10 h-10 rounded-full bg-red-100 flex items-center justify-center mb-4">
              <span
                class="w-5 h-5 flex items-center text-red-500"
                v-html="SVG.delete_forever"
              ></span>
            </div>
            <h2 class="font-semibold text-gray-900 mb-1">Permanently delete?</h2>
            <p class="text-sm text-gray-500">
              <strong class="text-gray-700">{{ trashDelTarget.original_name }}</strong> and all its
              files will be permanently deleted. This cannot be undone.
            </p>
          </div>
          <div class="px-6 pb-5 flex justify-end gap-2">
            <button
              class="px-4 py-2 rounded-lg text-sm text-gray-600 hover:bg-gray-100 transition-colors"
              @click="trashDelTarget = null"
            >
              Cancel
            </button>
            <button
              :disabled="trashDeleting"
              class="px-4 py-2 rounded-lg text-sm font-medium text-white transition-colors"
              :class="
                trashDeleting ? 'bg-red-300 cursor-not-allowed' : 'bg-red-600 hover:bg-red-700'
              "
              @click="confirmPermanentDelete"
            >
              {{ trashDeleting ? 'Deleting…' : 'Delete forever' }}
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
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.25s;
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
.queue-slide-enter-active,
.queue-slide-leave-active {
  transition:
    opacity 0.2s,
    transform 0.2s;
}
.queue-slide-enter-from,
.queue-slide-leave-to {
  opacity: 0;
  transform: translateY(8px);
}
.bulk-bar-enter-active,
.bulk-bar-leave-active {
  transition:
    opacity 0.15s,
    transform 0.15s;
}
.bulk-bar-enter-from,
.bulk-bar-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}
</style>
