<script setup lang="ts">
import { ref, computed, watch, onUnmounted, nextTick } from 'vue'
import {
  useAssets,
  fmtSize,
  fmtAge,
  mediaUrl,
  type Asset,
  VIDEO_MAX_MB,
  IMAGE_MAX_MB,
  TranscodeTimeoutError,
} from '@/composables/useAssets'
import { useAuthStore } from '@/stores/auth'
import { problemKind } from '@/utils/apiError'

// ── Props / emits ────────────────────────────────────────────────────────────

const props = defineProps<{
  modelValue: boolean
  types?: string[] // e.g. ['image'], ['video','pdf']. Empty = all types.
  currentValue?: string // Asset ID already selected on the field (pre-selects on open)
  browseOnly?: boolean // Hide selection UI — used when opening from toolbar
  tutorialId?: string // Step 20: passed by builder panels for ref tracking
  blockId?: string // Step 20: block that references the asset
  multiple?: boolean // Allow selecting multiple assets; emits Asset[] on confirm
  purpose?: string // Pre-filter by asset purpose (e.g. 'product')
}>()

const emit = defineEmits<{
  'update:modelValue': [boolean]
  select: [assetId: string]
  'select-multiple': [assets: Asset[]]
}>()

// ── Composable ───────────────────────────────────────────────────────────────

const {
  assets,
  loading,
  uploading,
  uploadProgress,
  uploadFileName,
  hasMore,
  total,
  fetchPage,
  fetchMore,
  uploadAsset,
  deleteAsset,
  cancelUpload,
  patchAsset,
  retryTranscode,
  registerRef,
} = useAssets()

// ── Local state ──────────────────────────────────────────────────────────────

const search = ref('')
const selected = ref<string | null>(null)
const fileInput = ref<HTMLInputElement | null>(null)
const uploadError = ref<string | null>(null)
const uploadPhase = ref<'idle' | 'sending' | 'processing'>('idle')

// Templates can't reach window globals like `navigator`, so wrap it here.
function copyToClipboard(text: string) {
  navigator.clipboard?.writeText(text).catch(() => {
    /* clipboard blocked (e.g. non-HTTPS); ignore */
  })
}

// Feature 2 — type filter tabs
const activeTypeFilter = ref<string>('all')

// Feature 5 — delete
const deleteTarget = ref<string | null>(null) // asset ID pending confirmation
const deleting = ref(false)

// Feature 6 — sort
const sortOrder = ref<'newest' | 'oldest' | 'name'>('newest')

// Feature 7 — view mode
const viewMode = ref<'grid' | 'list'>('grid')

// Feature 9 — detail panel
const detailAsset = ref<Asset | null>(null)

// Step 14 — alt-text inline edit
const altTextEdit = ref('')
const altSaved = ref(false)
let altTimer: ReturnType<typeof setTimeout> | null = null

// Step 15 — retry in progress
const retrying = ref(false)

// Step 19 — transcode timeout feedback
const transcodeTimeout = ref(false)

// Step 20 — in-use second-confirm
const inUseTutorials = ref<Array<{ id: string; title: string }>>([])
const inUsePlaces = ref<string[]>([]) // other places than tutorials: a shop product, a series
const inUseTarget = ref<string | null>(null)
// The server lets only editors and admins delete a file that is in use
const mayForce = computed(() => useAuthStore().hasRole('admin', 'editor'))

// Feature 1 — drag-and-drop
const dragCounter = ref(0) // counter avoids flicker on child enter/leave
const isDragging = computed(() => dragCounter.value > 0)

// Feature 11 — keyboard nav
const focusIndex = ref(-1)
const galleryEl = ref<HTMLElement | null>(null)

// Multiple selection
const multiSelected = ref<Set<string>>(new Set())

// ── Derived ──────────────────────────────────────────────────────────────────

// Accept string for the hidden file input
const acceptAttr = computed(() => {
  if (!props.types?.length) return '*/*'
  const map: Record<string, string> = {
    image: 'image/jpeg,image/png,image/gif,image/webp',
    video: 'video/mp4,video/quicktime,video/x-msvideo,video/x-matroska,video/webm',
    pdf: 'application/pdf',
  }
  return props.types.map(t => map[t] ?? '*/*').join(',')
})

// Whether to show type filter tabs (only when caller allows >1 type)
const showTypeTabs = computed(() => !props.types?.length || props.types.length > 1)

// Counts per type for the tab labels
const typeCounts = computed(() => {
  const base = props.types?.length
    ? assets.value.filter(a => props.types!.includes(a.asset_type))
    : assets.value
  return {
    all: base.length,
    image: base.filter(a => a.asset_type === 'image').length,
    video: base.filter(a => a.asset_type === 'video').length,
    pdf: base.filter(a => a.asset_type === 'pdf').length,
  }
})

// Filtered + sorted list.
// Type and search filtering is now backend-powered; this computed only applies
// caller-type restriction (safety) and the client-side sort on loaded items.
const displayList = computed(() => {
  let list = assets.value

  // Restrict to caller-allowed types (backend should already filter, but belt-and-braces)
  if (props.types?.length) {
    list = list.filter(a => props.types!.includes(a.asset_type))
  }

  // Sort loaded items (backend always returns newest-first; re-sort here for other orders)
  const arr = [...list]
  if (sortOrder.value === 'newest') arr.sort((a, b) => b.uploaded_at.localeCompare(a.uploaded_at))
  else if (sortOrder.value === 'oldest')
    arr.sort((a, b) => a.uploaded_at.localeCompare(b.uploaded_at))
  else arr.sort((a, b) => a.original_name.localeCompare(b.original_name))

  return arr
})

// Feature 12 — contextual empty message
const emptyMessage = computed(() => {
  if (search.value.trim()) return `No results for "${search.value.trim()}"`
  const t = activeTypeFilter.value
  if (t === 'image') return 'No images yet — drag one in or click Upload'
  if (t === 'video') return 'No videos uploaded yet'
  if (t === 'pdf') return 'No PDFs uploaded yet'
  if (props.types?.length === 1) {
    const label = { image: 'images', video: 'videos', pdf: 'PDFs' }[props.types[0]] ?? 'assets'
    return `No ${label} yet — drag one in or click Upload`
  }
  return 'No assets yet — drag one in or click Upload'
})

// ── Lifecycle ────────────────────────────────────────────────────────────────

function _fetchCurrent() {
  const type = activeTypeFilter.value !== 'all' ? activeTypeFilter.value : null
  const q = search.value.trim() || null
  fetchPage({ type, q, purpose: props.purpose ?? null })
}

watch(
  () => props.modelValue,
  open => {
    if (open) {
      // Feature 4 — pre-select current value
      selected.value = props.currentValue ?? null
      search.value = ''
      uploadError.value = null
      uploadPhase.value = 'idle'
      deleteTarget.value = null
      detailAsset.value = null
      focusIndex.value = -1
      dragCounter.value = 0
      altSaved.value = false
      transcodeTimeout.value = false
      inUseTutorials.value = []
      inUseTarget.value = null
      multiSelected.value = new Set()

      // Default tab to the single type if caller restricted to one
      activeTypeFilter.value = props.types?.length === 1 ? props.types[0] : 'all'

      _fetchCurrent()
    } else {
      window.removeEventListener('paste', onPaste)
    }
  },
)

// Step 13 — debounced backend search
let _searchTimer: ReturnType<typeof setTimeout> | null = null
watch(search, () => {
  if (_searchTimer) clearTimeout(_searchTimer)
  _searchTimer = setTimeout(_fetchCurrent, 300)
})

// Backend type filter
watch(activeTypeFilter, _fetchCurrent)

// Step 14 — sync alt-text input when detail changes
watch(detailAsset, asset => {
  altTextEdit.value = asset?.alt_text ?? ''
  altSaved.value = false
})

// Feature 10 — clipboard paste: register when dialog opens
watch(
  () => props.modelValue,
  open => {
    if (open) window.addEventListener('paste', onPaste)
    else window.removeEventListener('paste', onPaste)
  },
)

onUnmounted(() => window.removeEventListener('paste', onPaste))

// ── Actions ──────────────────────────────────────────────────────────────────

function close() {
  emit('update:modelValue', false)
}

function confirm() {
  if (props.multiple) {
    if (multiSelected.value.size === 0) return
    const selectedAssets = assets.value.filter(a => multiSelected.value.has(a.id))
    emit('select-multiple', selectedAssets)
    close()
    return
  }
  if (!selected.value) return
  if (props.tutorialId && props.blockId) {
    registerRef(selected.value, props.tutorialId, props.blockId).catch(() => {})
  }
  emit('select', selected.value)
  close()
}

function toggleMultiSelect(asset: Asset) {
  const next = new Set(multiSelected.value)
  if (next.has(asset.id)) next.delete(asset.id)
  else next.add(asset.id)
  multiSelected.value = next
}

// Feature 3 — double-click to select
function onDblClick(asset: Asset) {
  if (props.multiple) {
    toggleMultiSelect(asset)
    return
  }
  selected.value = asset.id
  confirm()
}

// Feature 9 — detail panel
function openDetail(asset: Asset) {
  selected.value = asset.id
  detailAsset.value = asset
}

function thumbnailUrl(asset: Asset): string {
  return mediaUrl(asset.id)
}

function videoThumbUrl(asset: Asset): string | null {
  return asset.thumbnail_path ? mediaUrl(asset.id, 'thumbnail') : null
}

// ── Upload ───────────────────────────────────────────────────────────────────

async function handleFiles(files: FileList | File[]) {
  const arr = Array.from(files)
  if (!arr.length) return
  uploadError.value = null // Step 1: always clear previous error before new attempt

  for (const file of arr) {
    // Step 3: reject oversized files before touching the network
    const sizeMb = file.size / (1024 * 1024)
    if (file.type.startsWith('video/') && sizeMb > VIDEO_MAX_MB) {
      uploadError.value = `"${file.name}" exceeds the ${VIDEO_MAX_MB} MB video limit`
      continue
    }
    if (file.type.startsWith('image/') && sizeMb > IMAGE_MAX_MB) {
      uploadError.value = `"${file.name}" exceeds the ${IMAGE_MAX_MB} MB image limit`
      continue
    }

    uploadPhase.value = 'sending'
    try {
      const asset = await uploadAsset(file)
      selected.value = asset.id
      detailAsset.value = asset
      uploadPhase.value = 'idle'
    } catch (err: any) {
      uploadPhase.value = 'idle'
      if (err instanceof TranscodeTimeoutError) {
        transcodeTimeout.value = true
      } else if ((err as any)?.status !== -1) {
        uploadError.value = err?.message ?? 'Upload failed'
      }
    }
  }
  if (fileInput.value) fileInput.value.value = ''
}

// Watch uploading to switch from 'sending' (xhr progress) to 'processing' (polling)
watch(uploadProgress, val => {
  if (val === 100 && uploading.value) uploadPhase.value = 'processing'
})

function onFileChange(e: Event) {
  const files = (e.target as HTMLInputElement).files
  if (files) handleFiles(files)
}

// Feature 1 — drag-and-drop
function onDragEnter(e: DragEvent) {
  e.preventDefault()
  dragCounter.value++
}
function onDragLeave() {
  dragCounter.value = Math.max(0, dragCounter.value - 1)
}
function onDragOver(e: DragEvent) {
  e.preventDefault()
}
function onDrop(e: DragEvent) {
  e.preventDefault()
  dragCounter.value = 0
  const files = e.dataTransfer?.files
  if (files) handleFiles(files)
}

// Feature 10 — clipboard paste
const pasteToast = ref(false)
async function onPaste(e: ClipboardEvent) {
  if (!props.modelValue) return
  const items = Array.from(e.clipboardData?.items ?? [])
  const imageItem = items.find(i => i.type.startsWith('image/'))
  if (!imageItem) return
  const file = imageItem.getAsFile()
  if (!file) return
  pasteToast.value = true
  setTimeout(() => {
    pasteToast.value = false
  }, 2500)
  await handleFiles([file])
}

// Step 14 — save alt-text on blur
async function saveAltText() {
  if (!detailAsset.value) return
  const newVal = altTextEdit.value
  if (newVal === detailAsset.value.alt_text) return
  await patchAsset(detailAsset.value.id, { alt_text: newVal })
  detailAsset.value = { ...detailAsset.value, alt_text: newVal }
  altSaved.value = true
  if (altTimer) clearTimeout(altTimer)
  altTimer = setTimeout(() => {
    altSaved.value = false
  }, 2000)
}

// Step 15 — retry failed transcode
async function onRetry() {
  if (!detailAsset.value) return
  retrying.value = true
  try {
    await retryTranscode(detailAsset.value.id)
    detailAsset.value = {
      ...detailAsset.value,
      transcode_status: 'pending',
      transcode_progress: null,
      error_message: null,
    }
  } finally {
    retrying.value = false
  }
}

// Feature 5 — delete (with Step 20 in-use 409 handling)
async function confirmDelete(id: string) {
  deleting.value = true
  try {
    await deleteAsset(id)
    if (selected.value === id) selected.value = null
    if (detailAsset.value?.id === id) detailAsset.value = null
    deleteTarget.value = null
  } catch (err: any) {
    if (problemKind(err) === 'file-in-use') {
      const data = err.response.data
      inUseTutorials.value = data?.tutorials ?? []
      inUsePlaces.value = data?.places ?? []
      inUseTarget.value = id
    } else {
      uploadError.value = "The file wasn't deleted. Please try again."
    }
    deleteTarget.value = null
  } finally {
    deleting.value = false
  }
}

async function forceDelete() {
  if (!inUseTarget.value) return
  deleting.value = true
  try {
    const id = inUseTarget.value
    await deleteAsset(id, true)
    if (selected.value === id) selected.value = null
    if (detailAsset.value?.id === id) detailAsset.value = null
    inUseTarget.value = null
    inUseTutorials.value = []
  } finally {
    deleting.value = false
  }
}

// Feature 11 — keyboard navigation
const COLS = computed(() => (viewMode.value === 'grid' ? 4 : 1))

function onKeydown(e: KeyboardEvent) {
  const len = displayList.value.length
  if (!len) return

  if (e.key === 'ArrowRight') {
    e.preventDefault()
    focusIndex.value = Math.min(focusIndex.value + 1, len - 1)
  } else if (e.key === 'ArrowLeft') {
    e.preventDefault()
    focusIndex.value = Math.max(focusIndex.value - 1, 0)
  } else if (e.key === 'ArrowDown') {
    e.preventDefault()
    focusIndex.value = Math.min(focusIndex.value + COLS.value, len - 1)
  } else if (e.key === 'ArrowUp') {
    e.preventDefault()
    focusIndex.value = Math.max(focusIndex.value - COLS.value, 0)
  } else if (e.key === 'Enter' && focusIndex.value >= 0) {
    e.preventDefault()
    const asset = displayList.value[focusIndex.value]
    if (asset) {
      selected.value = asset.id
      confirm()
    }
  } else {
    return
  }

  // Scroll focused card into view
  nextTick(() => {
    const cards = galleryEl.value?.querySelectorAll<HTMLElement>('[data-card]')
    cards?.[focusIndex.value]?.focus()
  })
}
</script>

<template>
  <v-dialog
    :model-value="modelValue"
    :max-width="detailAsset ? 1100 : 800"
    scrollable
    @update:model-value="emit('update:modelValue', $event)"
    @keydown="onKeydown"
  >
    <v-card class="ap-card">
      <!-- ── Header ──────────────────────────────────────────────────────────── -->
      <div class="ap-header">
        <div class="ap-header-left">
          <AppIcon icon="photo_library_outline" size="18" class="mr-2 text-b-subtle" />
          <span class="ap-title">Asset library</span>
        </div>
        <div class="ap-header-right">
          <!-- View toggle -->
          <div class="icon-toggle">
            <button
              :class="['icon-toggle-btn', viewMode === 'grid' ? 'icon-toggle-btn--on' : '']"
              title="Grid view"
              @click="viewMode = 'grid'"
            >
              <AppIcon icon="grid_view_outline" size="15" />
            </button>
            <button
              :class="['icon-toggle-btn', viewMode === 'list' ? 'icon-toggle-btn--on' : '']"
              title="List view"
              @click="viewMode = 'list'"
            >
              <AppIcon icon="format_list_bulleted" size="15" />
            </button>
          </div>

          <!-- Hidden file input -->
          <input
            ref="fileInput"
            type="file"
            :accept="acceptAttr"
            class="hidden-input"
            @change="onFileChange"
          />

          <!-- Upload — small outlined, not dominant -->
          <button
            class="upload-btn"
            :class="{ 'upload-btn--loading': uploading }"
            :disabled="uploading"
            @click="fileInput?.click()"
          >
            <AppIcon icon="upload" size="14" class="mr-1" />
            <span>{{ uploading ? 'Uploading…' : 'Upload' }}</span>
          </button>

          <!-- Close -->
          <button class="close-btn" @click="close">
            <AppIcon icon="close" size="16" />
          </button>
        </div>
      </div>

      <!-- ── Toolbar ────────────────────────────────────────────────────────── -->
      <div class="ap-toolbar">
        <!-- Search -->
        <div class="search-wrap">
          <AppIcon icon="search" size="15" class="search-icon text-b-subtle" />
          <input
            v-model="search"
            type="text"
            placeholder="Search by filename…"
            class="search-input"
          />
          <button v-if="search" class="search-clear" @click="search = ''">
            <AppIcon icon="close" size="13" />
          </button>
        </div>

        <!-- Sort -->
        <div class="pill-group">
          <button
            v-for="[val, label] in [
              ['newest', 'Newest'],
              ['oldest', 'Oldest'],
              ['name', 'A–Z'],
            ] as const"
            :key="val"
            :class="['pill-btn', sortOrder === val ? 'pill-btn--on' : '']"
            @click="sortOrder = val"
          >
            {{ label }}
          </button>
        </div>

        <!-- Type filter tabs (only when multiple types allowed) -->
        <div v-if="showTypeTabs" class="pill-group ml-auto">
          <button
            v-for="[key, label] in [
              ['all', 'All'],
              ['image', 'Images'],
              ['video', 'Videos'],
              ['pdf', 'PDFs'],
            ] as const"
            :key="key"
            :class="['pill-btn', activeTypeFilter === key ? 'pill-btn--on' : '']"
            @click="activeTypeFilter = key"
          >
            {{ label }}
            <span class="pill-count">{{ typeCounts[key] }}</span>
          </button>
        </div>
      </div>

      <!-- ── Paste toast ─────────────────────────────────────────────────────── -->
      <transition name="toast-slide">
        <div v-if="pasteToast" class="paste-toast">
          <AppIcon icon="content_paste" size="13" class="mr-1" />
          Pasted image detected — uploading…
        </div>
      </transition>

      <!-- ── Upload error ───────────────────────────────────────────────────── -->
      <div v-if="uploadError" class="px-4 pt-2" style="flex-shrink: 0">
        <v-alert type="error" density="compact" closable @click:close="uploadError = null">
          {{ uploadError }}
        </v-alert>
      </div>

      <!-- ── Step 19: transcode timeout notice ────────────────────────────── -->
      <div v-if="transcodeTimeout" class="timeout-notice" style="flex-shrink: 0">
        <AppIcon icon="schedule_outline" size="15" class="mr-1 text-st-warning" />
        <span
          >Still processing — this may take a few minutes for large files. We'll notify you when
          it's ready.</span
        >
        <button class="timeout-dismiss" @click="transcodeTimeout = false">
          <AppIcon icon="close" size="13" />
        </button>
      </div>

      <!-- ── Step 20: in-use second-confirm ───────────────────────────────── -->
      <transition name="fade">
        <div v-if="inUseTarget" class="inuse-overlay" style="flex-shrink: 0">
          <AppIcon icon="link" size="16" class="mr-1.5 text-st-warning" />
          <div class="inuse-body">
            <p class="inuse-title">
              {{
                mayForce ? 'This file is in use:' : "This file is in use, so it can't be deleted:"
              }}
            </p>
            <p class="inuse-list">
              {{
                [...inUseTutorials.map(t => t.title || 'Untitled'), ...inUsePlaces].join(', ') ||
                'a tutorial that was deleted'
              }}
            </p>
          </div>
          <div class="inuse-actions">
            <button
              class="del-no"
              @click="
                () => {
                  inUseTarget = null
                  inUseTutorials = []
                }
              "
            >
              Cancel
            </button>
            <button v-if="mayForce" class="del-yes" :disabled="deleting" @click="forceDelete">
              Delete anyway
            </button>
          </div>
        </div>
      </transition>

      <!-- ── Body ──────────────────────────────────────────────────────────── -->
      <div class="ap-body">
        <!-- Gallery -->
        <div
          ref="galleryEl"
          class="gallery-area"
          :style="detailAsset ? 'flex:1; min-width:0;' : 'flex:1;'"
          @dragenter="onDragEnter"
          @dragleave="onDragLeave"
          @dragover="onDragOver"
          @drop="onDrop"
        >
          <!-- Drag overlay -->
          <transition name="fade">
            <div v-if="isDragging" class="drop-overlay">
              <div class="drop-inner">
                <AppIcon icon="cloud_upload" size="40" class="text-brand" />
                <p class="drop-label">Drop files to upload</p>
              </div>
            </div>
          </transition>

          <!-- Upload progress bar (pinned, non-blocking) -->
          <transition name="slide-down">
            <div v-if="uploadPhase !== 'idle'" class="upload-bar">
              <AppIcon icon="upload_file_outline" size="16" class="text-brand" />
              <div class="upload-bar-content">
                <div class="upload-bar-top">
                  <span class="upload-bar-name">{{ uploadFileName }}</span>
                  <span class="upload-bar-pct">
                    {{ uploadPhase === 'sending' ? `${uploadProgress}%` : 'Processing…' }}
                  </span>
                </div>
                <v-progress-linear
                  v-if="uploadPhase === 'sending'"
                  :model-value="uploadProgress"
                  color="#3b82f6"
                  height="3"
                  rounded
                  bg-color="#dbeafe"
                />
                <v-progress-linear
                  v-else
                  indeterminate
                  color="#3b82f6"
                  height="3"
                  rounded
                  bg-color="#dbeafe"
                />
              </div>
              <button
                v-if="uploadPhase === 'sending'"
                class="upload-cancel-btn"
                title="Cancel upload"
                @click="cancelUpload()"
              >
                <AppIcon icon="close" size="14" />
              </button>
            </div>
          </transition>

          <!-- Scroll area -->
          <div class="gallery-scroll">
            <!-- Loading -->
            <div v-if="loading" class="state-center">
              <v-progress-circular indeterminate color="#3b82f6" size="32" width="2" />
            </div>

            <!-- Empty -->
            <div v-else-if="!displayList.length" class="state-center state-empty">
              <div class="empty-icon-wrap">
                <AppIcon icon="image_not_supported_outline" size="32" class="text-b-faint" />
              </div>
              <p class="empty-title">Nothing here yet</p>
              <p class="empty-sub">{{ emptyMessage }}</p>
            </div>

            <!-- GRID -->
            <div v-else-if="viewMode === 'grid'" class="asset-grid">
              <div
                v-for="(asset, idx) in displayList"
                :key="asset.id"
                data-card
                class="asset-card"
                :class="{
                  'asset-card--selected': multiple
                    ? multiSelected.has(asset.id)
                    : selected === asset.id,
                  'asset-card--current':
                    !multiple && currentValue === asset.id && selected !== asset.id,
                  'asset-card--focused': focusIndex === idx,
                }"
                tabindex="0"
                @click="multiple ? toggleMultiSelect(asset) : openDetail(asset)"
                @dblclick="onDblClick(asset)"
                @focus="focusIndex = idx"
              >
                <!-- Thumb -->
                <div class="asset-thumb">
                  <img
                    v-if="asset.asset_type === 'image'"
                    :src="thumbnailUrl(asset)"
                    :alt="asset.alt_text || asset.original_name"
                    loading="lazy"
                  />
                  <template v-else-if="asset.asset_type === 'video'">
                    <img
                      v-if="videoThumbUrl(asset)"
                      :src="videoThumbUrl(asset)!"
                      loading="lazy"
                      class="video-card-thumb"
                      alt=""
                    />
                    <video
                      v-else
                      :src="`${mediaUrl(asset.id)}#t=0.1`"
                      preload="metadata"
                      muted
                      playsinline
                      class="video-card-thumb"
                    />
                  </template>
                  <div v-else class="asset-thumb-fallback">
                    <AppIcon icon="picture_as_pdf_outline" size="26" class="text-b-faint" />
                  </div>
                  <div v-if="asset.asset_type === 'video'" class="video-play-badge">
                    <AppIcon icon="play_arrow" size="14" class="text-white" />
                  </div>
                  <!-- Selected overlay (single or multi) -->
                  <div
                    v-if="multiple ? multiSelected.has(asset.id) : selected === asset.id"
                    class="thumb-selected-overlay"
                  >
                    <div class="thumb-check">
                      <AppIcon icon="check" size="18" class="text-white" />
                    </div>
                  </div>
                </div>

                <!-- Meta strip -->
                <div class="asset-meta">
                  <p class="asset-name" :title="asset.original_name">{{ asset.original_name }}</p>
                  <p class="asset-size">
                    {{ fmtSize(asset.optimized_size_bytes ?? asset.size_bytes) }}
                  </p>
                </div>

                <!-- In-use badge -->
                <div
                  v-if="currentValue === asset.id && selected !== asset.id"
                  class="asset-inuse"
                  title="Currently in use"
                >
                  <AppIcon icon="link" size="14" class="text-white" />
                </div>

                <!-- Delete -->
                <div v-if="deleteTarget === asset.id" class="delete-confirm" @click.stop>
                  <span class="delete-confirm-label">
                    Move to trash?
                    <small>An admin can restore it for 7 days</small>
                  </span>
                  <div class="delete-confirm-actions">
                    <button class="del-no" @click.stop="deleteTarget = null">Cancel</button>
                    <button
                      class="del-yes"
                      :disabled="deleting"
                      @click.stop="confirmDelete(asset.id)"
                    >
                      Delete
                    </button>
                  </div>
                </div>
                <button
                  v-else
                  class="delete-btn"
                  title="Delete asset"
                  @click.stop="deleteTarget = asset.id"
                >
                  <AppIcon icon="delete_outline" size="14" class="text-white" />
                </button>
              </div>
            </div>

            <!-- LIST -->
            <table v-else class="asset-list">
              <thead>
                <tr>
                  <th style="width: 48px"></th>
                  <th>Name</th>
                  <th style="width: 72px">Size</th>
                  <th style="width: 64px">Type</th>
                  <th style="width: 84px">Uploaded</th>
                  <th style="width: 36px"></th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="(asset, idx) in displayList"
                  :key="asset.id"
                  data-card
                  class="asset-row"
                  :class="{
                    'asset-row--selected': selected === asset.id,
                    'asset-row--current': currentValue === asset.id && selected !== asset.id,
                  }"
                  tabindex="0"
                  @click="openDetail(asset)"
                  @dblclick="onDblClick(asset)"
                  @focus="focusIndex = idx"
                >
                  <td>
                    <div class="list-thumb">
                      <img
                        v-if="asset.asset_type === 'image'"
                        :src="thumbnailUrl(asset)"
                        loading="lazy"
                      />
                      <template v-else-if="asset.asset_type === 'video'">
                        <img
                          v-if="videoThumbUrl(asset)"
                          :src="videoThumbUrl(asset)!"
                          loading="lazy"
                          class="video-card-thumb"
                          alt=""
                        />
                        <video
                          v-else
                          :src="`${mediaUrl(asset.id)}#t=0.1`"
                          preload="metadata"
                          muted
                          playsinline
                          class="video-card-thumb"
                        />
                      </template>
                      <AppIcon
                        v-else
                        icon="picture_as_pdf_outline"
                        size="18"
                        class="text-b-faint"
                      />
                    </div>
                  </td>
                  <td>
                    <span class="list-name" :title="asset.original_name">{{
                      asset.original_name
                    }}</span>
                    <AppIcon
                      v-if="currentValue === asset.id"
                      icon="link"
                      size="11"
                      class="ml-1 text-b-ink2"
                    />
                  </td>
                  <td class="list-meta">
                    {{ fmtSize(asset.optimized_size_bytes ?? asset.size_bytes) }}
                  </td>
                  <td class="list-meta">
                    <span :class="['type-badge', `type-badge--${asset.asset_type}`]">{{
                      asset.asset_type
                    }}</span>
                  </td>
                  <td class="list-meta">{{ fmtAge(asset.uploaded_at) }}</td>
                  <td @click.stop>
                    <div v-if="deleteTarget === asset.id" class="d-flex gap-1 align-center">
                      <button class="del-yes" :disabled="deleting" @click="confirmDelete(asset.id)">
                        ✓
                      </button>
                      <button class="del-no" @click="deleteTarget = null">✕</button>
                    </div>
                    <button v-else class="list-del-btn" @click="deleteTarget = asset.id">
                      <AppIcon icon="delete_outline" size="14" />
                    </button>
                  </td>
                </tr>
              </tbody>
            </table>

            <!-- Load more -->
            <div v-if="hasMore" class="load-more-row">
              <button
                class="load-more-btn"
                :disabled="loading"
                @click="
                  fetchMore({
                    type: activeTypeFilter !== 'all' ? activeTypeFilter : null,
                    q: search.trim() || null,
                  })
                "
              >
                <span v-if="loading" class="load-more-spinner">
                  <v-progress-circular indeterminate color="#3b82f6" size="14" width="2" />
                </span>
                <span v-else>Load more</span>
              </button>
              <span class="load-more-hint">{{ assets.length }} of {{ total }}</span>
            </div>
          </div>
          <!-- /gallery-scroll -->
        </div>
        <!-- /gallery-area -->

        <!-- ── Detail panel ──────────────────────────────────────────────────── -->
        <transition name="slide-right">
          <div v-if="detailAsset" class="detail-panel">
            <div class="detail-preview">
              <img
                v-if="detailAsset.asset_type === 'image'"
                :src="thumbnailUrl(detailAsset)"
                :alt="detailAsset.alt_text || detailAsset.original_name"
              />
              <video
                v-else-if="detailAsset.asset_type === 'video'"
                :key="detailAsset.id"
                :src="mediaUrl(detailAsset.id)"
                controls
                class="detail-video"
              />
              <div v-else class="detail-preview-fallback">
                <AppIcon icon="picture_as_pdf_outline" size="48" class="text-b-faint" />
              </div>
              <button class="detail-close" @click="detailAsset = null" title="Close detail">
                <AppIcon icon="close" size="14" />
              </button>
            </div>

            <div class="detail-body">
              <p class="detail-filename" :title="detailAsset.original_name">
                {{ detailAsset.original_name }}
              </p>

              <div class="detail-rows">
                <div class="detail-row">
                  <span class="detail-label">Type</span>
                  <span :class="['type-badge', `type-badge--${detailAsset.asset_type}`]">{{
                    detailAsset.asset_type
                  }}</span>
                </div>
                <div class="detail-row">
                  <span class="detail-label">Original</span>
                  <span class="detail-value">{{ fmtSize(detailAsset.size_bytes) }}</span>
                </div>
                <div v-if="detailAsset.optimized_size_bytes" class="detail-row">
                  <span class="detail-label">Optimized</span>
                  <span class="detail-value">{{ fmtSize(detailAsset.optimized_size_bytes) }}</span>
                </div>
                <div class="detail-row">
                  <span class="detail-label">Uploaded</span>
                  <span class="detail-value">{{ fmtAge(detailAsset.uploaded_at) }}</span>
                </div>
                <div v-if="detailAsset.asset_type === 'video'" class="detail-row">
                  <span class="detail-label">Status</span>
                  <span class="detail-value">{{ detailAsset.transcode_status }}</span>
                </div>
                <div class="detail-row">
                  <span class="detail-label">ID</span>
                  <span class="detail-id" :title="detailAsset.id"
                    >{{ detailAsset.id.slice(0, 8) }}…</span
                  >
                  <button
                    class="copy-btn"
                    title="Copy full ID"
                    @click="copyToClipboard(detailAsset!.id)"
                  >
                    <AppIcon icon="content_copy" size="11" />
                  </button>
                </div>

                <!-- Step 14: editable alt-text -->
                <div class="detail-row detail-row--alt">
                  <span class="detail-label" style="padding-top: 3px">Alt text</span>
                  <div class="alt-wrap">
                    <textarea
                      v-model="altTextEdit"
                      class="alt-input"
                      placeholder="Describe for accessibility…"
                      rows="2"
                      maxlength="500"
                      @blur="saveAltText"
                    />
                    <span v-if="altSaved" class="alt-saved">Saved</span>
                  </div>
                </div>

                <!-- Step 15: transcode error + retry -->
                <div
                  v-if="
                    detailAsset.asset_type === 'video' && detailAsset.transcode_status === 'failed'
                  "
                  class="transcode-error"
                >
                  <AppIcon icon="error_outline" size="13" class="mr-1 text-st-danger" />
                  <span class="transcode-error-msg">{{
                    detailAsset.error_message || 'Transcode failed'
                  }}</span>
                </div>
              </div>

              <!-- Step 15: retry button -->
              <button
                v-if="
                  detailAsset.asset_type === 'video' && detailAsset.transcode_status === 'failed'
                "
                class="retry-btn"
                :disabled="retrying"
                @click="onRetry"
              >
                <AppIcon icon="refresh" size="13" class="mr-1" />
                {{ retrying ? 'Retrying…' : 'Retry transcode' }}
              </button>

              <button
                v-if="!browseOnly"
                class="use-btn"
                @click="
                  () => {
                    selected = detailAsset!.id
                    confirm()
                  }
                "
              >
                <AppIcon icon="check_circle_outline" size="14" class="mr-1" />
                Use this asset
              </button>
            </div>
          </div>
        </transition>
      </div>
      <!-- /ap-body -->

      <!-- ── Footer ─────────────────────────────────────────────────────────── -->
      <div class="ap-footer">
        <span class="footer-count">
          {{ assets.length }}{{ hasMore ? ` of ${total}` : '' }}
          {{ total === 1 ? 'asset' : 'assets' }}
          <template v-if="!browseOnly && multiple && multiSelected.size > 0"
            >· <strong>{{ multiSelected.size }} selected</strong></template
          >
          <template v-else-if="!browseOnly && !multiple && selected"
            >· <strong>1 selected</strong></template
          >
        </span>
        <div class="footer-actions">
          <button class="footer-cancel" @click="close">
            {{ browseOnly ? 'Close' : 'Cancel' }}
          </button>
          <button
            v-if="!browseOnly && multiple"
            class="footer-select"
            :disabled="multiSelected.size === 0"
            @click="confirm"
          >
            Add {{ multiSelected.size > 0 ? multiSelected.size : '' }} image{{
              multiSelected.size !== 1 ? 's' : ''
            }}
          </button>
          <button
            v-else-if="!browseOnly"
            class="footer-select"
            :disabled="!selected"
            @click="confirm"
          >
            Select
          </button>
        </div>
      </div>
    </v-card>
  </v-dialog>
</template>

<style scoped>
/* ── Reset / base ─────────────────────────────────────────────────────────── */
.hidden-input {
  display: none;
}

/* ── Card shell ───────────────────────────────────────────────────────────── */
.ap-card {
  max-height: 82vh;
  display: flex;
  flex-direction: column;
  border-radius: var(--brand-radius) !important;
  overflow: hidden;
  box-shadow:
    0 20px 60px rgba(0, 0, 0, 0.18),
    0 4px 16px rgba(0, 0, 0, 0.08) !important;
}

/* ── Header ───────────────────────────────────────────────────────────────── */
.ap-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 18px 13px;
  border-bottom: 1px solid #f0f0f0;
  background: #fff;
  flex-shrink: 0;
}
.ap-header-left {
  display: flex;
  align-items: center;
}
.ap-title {
  font-size: 14px;
  font-weight: 700;
  color: #111827;
  letter-spacing: -0.01em;
}
.ap-header-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* Icon toggle (grid/list) */
.icon-toggle {
  display: flex;
  border: 1px solid #e5e7eb;
  border-radius: var(--brand-radius);
  overflow: hidden;
  background: #f9fafb;
}
.icon-toggle-btn {
  padding: 5px 9px;
  border: none;
  background: transparent;
  cursor: pointer;
  color: #9ca3af;
  transition: all 0.12s;
  line-height: 1;
}
.icon-toggle-btn:hover {
  background: #f3f4f6;
  color: #374151;
}
.icon-toggle-btn--on {
  background: #fff;
  color: #3b82f6;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}

/* Upload button — small, outlined, not dominant */
.upload-btn {
  display: inline-flex;
  align-items: center;
  padding: 5px 12px;
  border-radius: var(--brand-radius);
  border: 1px solid #e5e7eb;
  background: #fff;
  font-size: 12px;
  font-weight: 600;
  color: #374151;
  cursor: pointer;
  transition: all 0.12s;
  white-space: nowrap;
}
.upload-btn:hover {
  border-color: #93c5fd;
  color: #1d4ed8;
  background: #eff6ff;
}
.upload-btn--loading {
  opacity: 0.65;
  cursor: not-allowed;
}

/* Close button */
.close-btn {
  width: 28px;
  height: 28px;
  border-radius: var(--brand-radius);
  border: 1px solid #e5e7eb;
  background: #f9fafb;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  color: #6b7280;
  transition: all 0.12s;
}
.close-btn:hover {
  background: #f3f4f6;
  color: #111827;
}

/* ── Toolbar ──────────────────────────────────────────────────────────────── */
.ap-toolbar {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 18px;
  background: #fafafa;
  border-bottom: 1px solid #f0f0f0;
  flex-shrink: 0;
  flex-wrap: wrap;
}

/* Search */
.search-wrap {
  position: relative;
  display: flex;
  align-items: center;
  border: 1px solid #e5e7eb;
  border-radius: var(--brand-radius);
  background: #fff;
  padding: 0 10px;
  gap: 6px;
  transition: border-color 0.12s;
}
.search-wrap:focus-within {
  border-color: #93c5fd;
  box-shadow: 0 0 0 3px #dbeafe;
}
.search-icon {
  flex-shrink: 0;
}
.search-input {
  border: none;
  outline: none;
  background: transparent;
  font-size: 12px;
  color: #374151;
  padding: 6px 0;
  width: 180px;
}
.search-input::placeholder {
  color: #d1d5db;
}
.search-clear {
  background: none;
  border: none;
  cursor: pointer;
  color: #9ca3af;
  padding: 0;
  line-height: 1;
}
.search-clear:hover {
  color: #374151;
}

/* Pill groups (sort + type tabs) */
.pill-group {
  display: flex;
  background: #f3f4f6;
  border-radius: var(--brand-radius);
  padding: 2px;
  gap: 1px;
}
.ml-auto {
  margin-left: auto;
}
.pill-btn {
  padding: 4px 10px;
  border: none;
  border-radius: var(--brand-radius);
  font-size: 11px;
  font-weight: 500;
  color: #6b7280;
  cursor: pointer;
  background: transparent;
  transition: all 0.12s;
  display: flex;
  align-items: center;
  gap: 4px;
}
.pill-btn:hover {
  color: #374151;
  background: #e9eaec;
}
.pill-btn--on {
  background: #fff;
  color: #1d4ed8;
  font-weight: 700;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}
.pill-count {
  font-size: 10px;
  background: #e5e7eb;
  border-radius: var(--brand-radius);
  padding: 0 5px;
  color: #6b7280;
  min-width: 16px;
  text-align: center;
  line-height: 1.6;
}
.pill-btn--on .pill-count {
  background: #dbeafe;
  color: #1d4ed8;
}

/* ── Paste toast ──────────────────────────────────────────────────────────── */
.paste-toast {
  display: flex;
  align-items: center;
  padding: 7px 18px;
  font-size: 12px;
  color: #1d4ed8;
  font-weight: 500;
  background: #eff6ff;
  border-bottom: 1px solid #dbeafe;
  flex-shrink: 0;
}
.toast-slide-enter-active,
.toast-slide-leave-active {
  transition: all 0.2s ease;
}
.toast-slide-enter-from,
.toast-slide-leave-to {
  opacity: 0;
  transform: translateY(-6px);
}

/* ── Body ─────────────────────────────────────────────────────────────────── */
.ap-body {
  flex: 1;
  overflow: hidden;
  display: flex;
  min-height: 0;
}

/* ── Gallery area ─────────────────────────────────────────────────────────── */
.gallery-area {
  position: relative;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

/* Drop overlay */
.drop-overlay {
  position: absolute;
  inset: 0;
  z-index: 20;
  background: rgba(239, 246, 255, 0.95);
  display: flex;
  align-items: center;
  justify-content: center;
  pointer-events: none;
}
.drop-inner {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  border: 2px dashed #93c5fd;
  border-radius: var(--brand-radius);
  padding: 40px 60px;
  background: rgba(255, 255, 255, 0.6);
}
.drop-label {
  font-size: 14px;
  font-weight: 600;
  color: #3b82f6;
}
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.15s;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

/* Upload progress bar */
.upload-bar {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 18px;
  background: #fff;
  border-bottom: 1px solid #e5e7eb;
  flex-shrink: 0;
}
.upload-bar-content {
  flex: 1;
  min-width: 0;
}
.upload-bar-top {
  display: flex;
  justify-content: space-between;
  margin-bottom: 5px;
}
.upload-bar-name {
  font-size: 11px;
  font-weight: 600;
  color: #1e40af;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 260px;
}
.upload-bar-pct {
  font-size: 11px;
  color: #6b7280;
  white-space: nowrap;
}
.slide-down-enter-active,
.slide-down-leave-active {
  transition: all 0.2s ease;
}
.slide-down-enter-from,
.slide-down-leave-to {
  opacity: 0;
  transform: translateY(-8px);
}

.upload-cancel-btn {
  flex-shrink: 0;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  border: 1px solid #e5e7eb;
  background: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  color: #6b7280;
  transition: all 0.12s;
}
.upload-cancel-btn:hover {
  background: #fef2f2;
  color: #ef4444;
  border-color: #fca5a5;
}

/* Scroll area */
.gallery-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 18px 20px;
}

/* State centers */
.state-center {
  min-height: 260px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.state-empty {
  flex-direction: column;
  gap: 6px;
}
.empty-icon-wrap {
  width: 56px;
  height: 56px;
  border-radius: var(--brand-radius);
  background: #f3f4f6;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 4px;
}
.empty-title {
  font-size: 14px;
  font-weight: 600;
  color: #374151;
}
.empty-sub {
  font-size: 12px;
  color: #9ca3af;
  text-align: center;
  max-width: 240px;
}

/* ── Grid ─────────────────────────────────────────────────────────────────── */
.asset-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}

.asset-card {
  position: relative;
  border-radius: var(--brand-radius);
  border: 2px solid #e5e7eb;
  overflow: hidden;
  cursor: pointer;
  background: #fff;
  outline: none;
  transition:
    border-color 0.15s,
    box-shadow 0.15s,
    transform 0.12s;
}
.asset-card:hover {
  border-color: #bfdbfe;
  box-shadow: 0 4px 12px rgba(59, 130, 246, 0.12);
  transform: translateY(-1px);
}
.asset-card:focus {
  box-shadow: 0 0 0 3px #dbeafe;
  border-color: #93c5fd;
}
.asset-card--selected {
  border-color: #3b82f6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.18);
}
.asset-card--selected:hover {
  transform: none;
}
.asset-card--current {
  border-color: #a78bfa;
}
.asset-card--focused {
  box-shadow: 0 0 0 3px #dbeafe;
}

/* Thumb — 4:3 ratio for landscape content */
.asset-thumb {
  width: 100%;
  aspect-ratio: 4/3;
  overflow: hidden;
  background: #f3f4f6;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
}
.asset-thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.video-card-thumb {
  width: 100%;
  height: 100%;
  object-fit: cover;
  pointer-events: none;
}
.asset-thumb-fallback {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 100%;
  background: #f3f4f6;
}

.video-play-badge {
  position: absolute;
  bottom: 5px;
  left: 5px;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: rgba(0, 0, 0, 0.55);
  border: 1.5px solid rgba(255, 255, 255, 0.6);
  display: flex;
  align-items: center;
  justify-content: center;
  pointer-events: none;
}

/* Selected overlay on thumb */
.thumb-selected-overlay {
  position: absolute;
  inset: 0;
  background: rgba(59, 130, 246, 0.15);
  display: flex;
  align-items: flex-start;
  justify-content: flex-end;
  padding: 6px;
}
.thumb-check {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: #3b82f6;
  border: 2.5px solid white;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.25);
}

/* Meta strip */
.asset-meta {
  padding: 6px 8px 8px;
  background: #fff;
}
.asset-name {
  font-size: 11px;
  font-weight: 500;
  color: #374151;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  line-height: 1.4;
}
.asset-size {
  font-size: 10px;
  color: #9ca3af;
  margin-top: 1px;
}

/* In-use badge */
.asset-inuse {
  position: absolute;
  top: 6px;
  right: 6px;
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: #7c3aed;
  border: 2.5px solid white;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.25);
}

/* Delete button — appears on hover */
.delete-btn {
  position: absolute;
  top: 6px;
  left: 6px;
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: rgba(239, 68, 68, 0.92);
  border: 2.5px solid rgba(255, 255, 255, 0.9);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0;
  transition: opacity 0.15s;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.25);
}
.asset-card:hover .delete-btn {
  opacity: 1;
}

.delete-confirm {
  position: absolute;
  inset: 0;
  background: rgba(15, 15, 15, 0.72);
  backdrop-filter: blur(3px);
  border-radius: var(--brand-radius);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  padding: 12px;
  z-index: 10;
}
.delete-confirm-label {
  font-size: 12px;
  color: #fff;
  font-weight: 700;
  letter-spacing: 0.01em;
}
.delete-confirm-label small {
  display: block;
  font-size: 10px;
  font-weight: 400;
  color: rgba(255, 255, 255, 0.55);
  margin-top: 2px;
  text-align: center;
}
.delete-confirm-actions {
  display: flex;
  gap: 6px;
}
.del-yes {
  font-size: 11px;
  padding: 4px 12px;
  border-radius: var(--brand-radius);
  background: #ef4444;
  color: white;
  border: none;
  cursor: pointer;
  font-weight: 700;
  transition: background 0.12s;
  box-shadow: 0 2px 6px rgba(239, 68, 68, 0.4);
}
.del-yes:hover:not(:disabled) {
  background: #dc2626;
}
.del-yes:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
.del-no {
  font-size: 11px;
  padding: 4px 12px;
  border-radius: var(--brand-radius);
  background: #fff;
  color: #374151;
  border: 1px solid #d1d5db;
  cursor: pointer;
  font-weight: 600;
  transition: background 0.12s;
}
.del-no:hover {
  background: #f3f4f6;
}
/* Over a picture, on the dark cover. */
.delete-confirm .del-no {
  background: rgba(255, 255, 255, 0.12);
  color: #fff;
  border-color: rgba(255, 255, 255, 0.2);
}
.delete-confirm .del-no:hover {
  background: rgba(255, 255, 255, 0.2);
}

/* ── List view ────────────────────────────────────────────────────────────── */
.asset-list {
  width: 100%;
  border-collapse: collapse;
}
.asset-list th {
  text-align: left;
  font-size: 10px;
  font-weight: 700;
  color: #9ca3af;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  padding: 6px 10px;
  border-bottom: 2px solid #f3f4f6;
  background: #fafafa;
  position: sticky;
  top: 0;
  z-index: 1;
}
.asset-row {
  cursor: pointer;
  transition: background 0.1s;
  outline: none;
  border-bottom: 1px solid #f9fafb;
}
.asset-row:hover {
  background: #f9fafb;
}
.asset-row:focus {
  background: #eff6ff;
  outline: none;
}
.asset-row--selected {
  background: #eff6ff;
}
.asset-row--current {
  background: #f5f3ff;
}
.asset-row td {
  padding: 8px 10px;
  vertical-align: middle;
}

.list-thumb {
  width: 40px;
  height: 40px;
  border-radius: var(--brand-radius);
  overflow: hidden;
  background: #f3f4f6;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.list-thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.list-name {
  font-size: 12px;
  font-weight: 500;
  color: #111827;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 220px;
  display: inline-block;
  vertical-align: middle;
}
.list-meta {
  font-size: 11px;
  color: #6b7280;
  white-space: nowrap;
}
.list-del-btn {
  background: none;
  border: none;
  cursor: pointer;
  color: #d1d5db;
  padding: 3px;
  border-radius: var(--brand-radius);
  transition: color 0.1s;
  line-height: 1;
}
.list-del-btn:hover {
  color: #ef4444;
  background: #fef2f2;
}

/* Type badges */
.type-badge {
  font-size: 9px;
  font-weight: 800;
  letter-spacing: 0.06em;
  padding: 2px 6px;
  border-radius: var(--brand-radius);
  text-transform: uppercase;
}
.type-badge--image {
  background: #dcfce7;
  color: #15803d;
}
.type-badge--video {
  background: #dbeafe;
  color: #1d4ed8;
}
.type-badge--pdf {
  background: #fee2e2;
  color: #b91c1c;
}

/* ── Detail panel ─────────────────────────────────────────────────────────── */
.detail-panel {
  width: 340px;
  flex-shrink: 0;
  border-left: 1px solid #f0f0f0;
  display: flex;
  flex-direction: column;
  background: #fff;
  overflow-y: auto;
}
.slide-right-enter-active,
.slide-right-leave-active {
  transition: all 0.2s ease;
}
.slide-right-enter-from,
.slide-right-leave-to {
  opacity: 0;
  transform: translateX(16px);
}

.detail-preview {
  width: calc(100% - 24px);
  min-height: 180px;
  overflow: hidden;
  background: #111827;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  flex-shrink: 0;
  padding: 12px;
  margin: 12px 12px 0;
  border-radius: var(--brand-radius);
}
.detail-preview img {
  max-width: 100%;
  max-height: 220px;
  width: auto;
  height: auto;
  object-fit: contain;
  border-radius: var(--chip-radius);
}
.detail-video {
  width: 100%;
  max-height: 280px;
  border-radius: var(--chip-radius);
  object-fit: contain;
  background: #000;
}
.detail-preview-fallback {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 100%;
  min-height: 156px;
}

.detail-close {
  position: absolute;
  top: 8px;
  right: 8px;
  width: 26px;
  height: 26px;
  border-radius: var(--brand-radius);
  background: rgba(0, 0, 0, 0.45);
  border: 1px solid rgba(255, 255, 255, 0.15);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  color: rgba(255, 255, 255, 0.85);
  transition: all 0.12s;
  z-index: 1;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.25);
  backdrop-filter: blur(4px);
}
.detail-close:hover {
  background: rgba(0, 0, 0, 0.65);
  color: #fff;
}

.detail-body {
  padding: 14px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.detail-filename {
  font-size: 12px;
  font-weight: 700;
  color: #111827;
  word-break: break-word;
  line-height: 1.4;
}
.detail-rows {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.detail-row {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 11px;
}
.detail-label {
  color: #9ca3af;
  width: 64px;
  flex-shrink: 0;
}
.detail-value {
  color: #374151;
  font-weight: 500;
}
.detail-id {
  font-family: var(--font-mono);
  font-size: 10px;
  color: #374151;
  font-weight: 500;
}
.copy-btn {
  background: none;
  border: none;
  cursor: pointer;
  color: #9ca3af;
  padding: 0 2px;
  vertical-align: middle;
  line-height: 1;
  transition: color 0.1s;
}
.copy-btn:hover {
  color: #3b82f6;
}

.use-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  padding: 8px 0;
  border-radius: var(--brand-radius);
  background: #3b82f6;
  color: white;
  border: none;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.12s;
  margin-top: 2px;
}
.use-btn:hover {
  background: #2563eb;
}

/* ── Load more ────────────────────────────────────────────────────────────── */
.load-more-row {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  padding: 12px 0 4px;
}
.load-more-btn {
  padding: 6px 18px;
  border-radius: var(--brand-radius);
  border: 1px solid #e5e7eb;
  background: #fff;
  font-size: 12px;
  font-weight: 600;
  color: #374151;
  cursor: pointer;
  transition: all 0.12s;
  min-width: 90px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
}
.load-more-btn:hover:not(:disabled) {
  border-color: #93c5fd;
  color: #1d4ed8;
  background: #eff6ff;
}
.load-more-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}
.load-more-hint {
  font-size: 11px;
  color: #9ca3af;
}

/* ── Alt-text ─────────────────────────────────────────────────────────────── */
.detail-row--alt {
  align-items: flex-start !important;
}
.alt-wrap {
  flex: 1;
  min-width: 0;
  position: relative;
}
.alt-input {
  width: 100%;
  border: 1px solid #e5e7eb;
  border-radius: var(--brand-radius);
  font-size: 11px;
  color: #374151;
  padding: 5px 8px;
  resize: none;
  outline: none;
  transition: border-color 0.12s;
  font-family: inherit;
  background: #fafafa;
  line-height: 1.4;
}
.alt-input:focus {
  border-color: #93c5fd;
  background: #fff;
  box-shadow: 0 0 0 3px #dbeafe;
}
.alt-input::placeholder {
  color: #d1d5db;
}
.alt-saved {
  font-size: 10px;
  color: #16a34a;
  font-weight: 600;
  position: absolute;
  bottom: -14px;
  right: 0;
}

/* ── Transcode error + retry ──────────────────────────────────────────────── */
.transcode-error {
  display: flex;
  align-items: flex-start;
  gap: 4px;
  background: #fef2f2;
  border: 1px solid #fca5a5;
  border-radius: var(--brand-radius);
  padding: 6px 8px;
  font-size: 10px;
  color: #dc2626;
  line-height: 1.4;
}
.transcode-error-msg {
  flex: 1;
  word-break: break-word;
}
.retry-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  padding: 7px 0;
  border-radius: var(--brand-radius);
  background: #fff;
  color: #374151;
  border: 1px solid #e5e7eb;
  font-size: 11px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.12s;
  margin-top: 2px;
}
.retry-btn:hover:not(:disabled) {
  border-color: #93c5fd;
  color: #1d4ed8;
  background: #eff6ff;
}
.retry-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

/* ── Step 19: timeout notice ──────────────────────────────────────────────── */
.timeout-notice {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  padding: 8px 16px;
  font-size: 12px;
  color: #92400e;
  line-height: 1.45;
  background: #fffbeb;
  border-bottom: 1px solid #fde68a;
}
.timeout-dismiss {
  background: none;
  border: none;
  cursor: pointer;
  color: #92400e;
  padding: 0;
  margin-left: auto;
  flex-shrink: 0;
  line-height: 1;
}
.timeout-dismiss:hover {
  color: #78350f;
}

/* ── Step 20: in-use second-confirm ──────────────────────────────────────── */
.inuse-overlay {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 10px 16px;
  background: #fffbeb;
  border-bottom: 1px solid #fde68a;
}
.inuse-body {
  flex: 1;
  min-width: 0;
}
.inuse-title {
  font-size: 12px;
  font-weight: 600;
  color: #92400e;
  margin: 0 0 2px;
}
.inuse-list {
  font-size: 11px;
  color: #78350f;
  margin: 0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.inuse-actions {
  display: flex;
  gap: 6px;
  flex-shrink: 0;
  align-items: center;
}

/* ── Footer ───────────────────────────────────────────────────────────────── */
.ap-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 18px;
  border-top: 1px solid #f0f0f0;
  background: #fff;
  flex-shrink: 0;
}
.footer-count {
  font-size: 12px;
  color: #9ca3af;
}
.footer-count strong {
  color: #374151;
}
.footer-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}
.footer-cancel {
  padding: 7px 16px;
  border-radius: var(--brand-radius);
  border: 1px solid #e5e7eb;
  background: #fff;
  font-size: 13px;
  font-weight: 500;
  color: #374151;
  cursor: pointer;
  transition: all 0.12s;
}
.footer-cancel:hover {
  background: #f9fafb;
  border-color: #d1d5db;
}
.footer-select {
  padding: 7px 18px;
  border-radius: var(--brand-radius);
  border: none;
  background: #3b82f6;
  font-size: 13px;
  font-weight: 600;
  color: white;
  cursor: pointer;
  transition: background 0.12s;
}
.footer-select:hover:not(:disabled) {
  background: #2563eb;
}
.footer-select:disabled {
  background: #bfdbfe;
  cursor: not-allowed;
}
</style>
