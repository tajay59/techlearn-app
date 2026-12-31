<script setup lang="ts">
import { ref, computed, watch, onUnmounted } from 'vue'
import {
  useAssets,
  type Asset,
  VIDEO_MAX_MB,
  IMAGE_MAX_MB,
  TranscodeTimeoutError,
} from '@/composables/useAssets'
import { useFocusReturn } from '@/composables/useFocusReturn'
import { useAuthStore } from '@/stores/auth'
import { apiErrorMessage, problemKind } from '@/utils/apiError'
import PickerDetail from './asset-picker/PickerDetail.vue'
import PickerGrid from './asset-picker/PickerGrid.vue'
import PickerList from './asset-picker/PickerList.vue'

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
  /** `alt`: how the library describes it, "" when it doesn't. */
  select: [assetId: string, alt: string]
  'select-multiple': [assets: Asset[]]
}>()

useFocusReturn(() => props.modelValue)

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

const TYPES = [
  ['all', 'All'],
  ['image', 'Images'],
  ['video', 'Videos'],
  ['pdf', 'PDFs'],
] as const
const SORTS = [
  ['newest', 'Newest'],
  ['oldest', 'Oldest'],
  ['name', 'A–Z'],
] as const
const VIEWS = [
  { mode: 'grid', name: 'Grid view', icon: 'grid_view_outline' },
  { mode: 'list', name: 'List view', icon: 'format_list_bulleted' },
] as const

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

const typeTabs = computed(() =>
  TYPES.filter(([key]) => key === 'all' || !props.types?.length || props.types.includes(key)),
)

// The server filters and sorts, over the whole library. A caller that takes
// two kinds gets a list of every kind, so the third is left out here.
const displayList = computed(() =>
  props.types?.length
    ? assets.value.filter(a => props.types!.includes(a.asset_type))
    : assets.value,
)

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

const failed = ref(false) // a list that never came isn't an empty library

async function _fetchCurrent() {
  const type = activeTypeFilter.value !== 'all' ? activeTypeFilter.value : null
  const q = search.value.trim() || null
  failed.value = false
  try {
    await fetchPage({ type, q, sort: sortOrder.value, purpose: props.purpose ?? null })
  } catch {
    failed.value = true
  }
}

function loadMore() {
  fetchMore({
    type: activeTypeFilter.value !== 'all' ? activeTypeFilter.value : null,
    q: search.value.trim() || null,
    sort: sortOrder.value,
    purpose: props.purpose ?? null,
  })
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

watch([activeTypeFilter, sortOrder], _fetchCurrent)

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
  const chosen = assets.value.find(a => a.id === selected.value)
  emit('select', selected.value, chosen?.alt_text ?? '')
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

const isChosen = (id: string) =>
  props.multiple ? multiSelected.value.has(id) : selected.value === id

function onOpen(asset: Asset) {
  if (props.multiple) toggleMultiSelect(asset)
  else openDetail(asset)
}

// Feature 9 — detail panel
function useDetail() {
  selected.value = detailAsset.value!.id
  confirm()
}
function openDetail(asset: Asset) {
  selected.value = asset.id
  detailAsset.value = asset
}

// ── Upload ───────────────────────────────────────────────────────────────────

const KINDS: Record<string, string> = { image: 'a picture', video: 'a video', pdf: 'a PDF' }
const kindOf = (mime: string) => (mime === 'application/pdf' ? 'pdf' : mime.split('/')[0])

/** Why a file of this kind can't be used here; empty if it can, or if the
 *  browser doesn't know the kind and the server has to look. */
function unwanted(name: string, kind: string): string {
  if (!props.types?.length || !KINDS[kind] || props.types.includes(kind)) return ''
  const wanted = props.types.map(t => KINDS[t] ?? t).join(' or ')
  return `“${name}” is ${KINDS[kind]}. Choose ${wanted} here.`
}

async function handleFiles(files: FileList | File[]) {
  const arr = Array.from(files)
  if (!arr.length) return
  uploadError.value = null // Step 1: always clear previous error before new attempt

  for (const file of arr) {
    const refused = unwanted(file.name, kindOf(file.type))
    if (refused) {
      uploadError.value = refused
      continue
    }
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
      uploadPhase.value = 'idle'
      uploadError.value = unwanted(file.name, asset.asset_type) || null
      if (uploadError.value) continue
      selected.value = asset.id
      detailAsset.value = asset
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
  if (unwanted(file.name, 'image')) return void handleFiles([file])
  pasteToast.value = true
  setTimeout(() => {
    pasteToast.value = false
  }, 2500)
  await handleFiles([file])
}

// Step 14 — save alt-text on blur
async function saveAltText(altText: string) {
  const asset = detailAsset.value
  if (!asset) return
  await patchAsset(asset.id, { alt_text: altText })
  if (detailAsset.value?.id === asset.id)
    detailAsset.value = { ...detailAsset.value, alt_text: altText }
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
  } catch (err) {
    uploadError.value = apiErrorMessage(err) ?? 'The video wasn’t started again. Please try again.'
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

function forgetInUse() {
  inUseTarget.value = null
  inUseTutorials.value = []
}

async function forceDelete() {
  if (!inUseTarget.value) return
  deleting.value = true
  try {
    const id = inUseTarget.value
    await deleteAsset(id, true)
    if (selected.value === id) selected.value = null
    if (detailAsset.value?.id === id) detailAsset.value = null
    forgetInUse()
  } finally {
    deleting.value = false
  }
}

// Feature 11 — keyboard navigation: the arrows go from file to file, Enter chooses.
/** The number of files in a line, as the grid lays them out now. */
function columns(cards: HTMLElement[]): number {
  const top = cards[0]?.getBoundingClientRect().top
  return cards.findIndex(c => c.getBoundingClientRect().top !== top) || 1
}

function onKeydown(e: KeyboardEvent) {
  const card = (e.target as HTMLElement).closest<HTMLElement>('[data-card]')
  const cards = [...(galleryEl.value?.querySelectorAll<HTMLElement>('[data-card]') ?? [])]
  if (!card) return
  if (e.key === 'Enter' && !props.browseOnly && !props.multiple) {
    e.preventDefault()
    onDblClick(displayList.value[focusIndex.value])
    return
  }
  const row = Math.max(columns(cards), 1)
  const step = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: row, ArrowUp: -row }[e.key]
  if (!step) return
  e.preventDefault()
  const next = Math.min(Math.max(focusIndex.value + step, 0), cards.length - 1)
  cards[next].focus()
}
</script>

<template>
  <VDialog
    :model-value="modelValue"
    max-width="1120"
    scrollable
    aria-labelledby="asset-picker-title"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <VCard class="flex !h-[82vh] !flex-none flex-col !text-b-ink">
      <div class="flex shrink-0 items-center gap-2 pb-2 pl-5 pr-3 pt-3.5">
        <h2 id="asset-picker-title" class="display mr-auto text-[17px] font-semibold">
          Asset library
        </h2>
        <input
          ref="fileInput"
          type="file"
          :accept="acceptAttr"
          class="hidden"
          aria-label="File to upload"
          @change="onFileChange"
        />
        <button type="button" class="btn" :disabled="uploading" @click="fileInput?.click()">
          <AppIcon icon="upload" size="17" />{{ uploading ? 'Uploading…' : 'Upload' }}
        </button>
        <button type="button" class="btn-icon" aria-label="Close library" @click="close">
          <AppIcon icon="close" size="20" />
        </button>
      </div>

      <div
        class="flex shrink-0 flex-wrap items-center gap-x-4 gap-y-2 border-b border-b-border px-5 pb-3"
      >
        <input
          v-model="search"
          type="search"
          aria-label="Search files by name, description or tag"
          placeholder="Name, description or tag…"
          class="field field-sm !w-56 max-sm:!w-full"
        />
        <div v-if="showTypeTabs" class="flex gap-1" role="group" aria-label="Type">
          <button
            v-for="[key, label] in typeTabs"
            :key="key"
            type="button"
            class="pick"
            :aria-pressed="activeTypeFilter === key"
            @click="activeTypeFilter = key"
          >
            {{ label }}
          </button>
        </div>
        <div class="ml-auto flex items-center gap-3 text-[13px]">
          <div class="flex gap-1" role="group" aria-label="Sort">
            <button
              v-for="[val, label] in SORTS"
              :key="val"
              type="button"
              class="pick"
              :aria-pressed="sortOrder === val"
              @click="sortOrder = val"
            >
              {{ label }}
            </button>
          </div>
          <div class="flex gap-1" role="group" aria-label="View">
            <button
              v-for="v in VIEWS"
              :key="v.mode"
              type="button"
              class="pick !px-2"
              :title="v.name"
              :aria-label="v.name"
              :aria-pressed="viewMode === v.mode"
              @click="viewMode = v.mode"
            >
              <AppIcon :icon="v.icon" size="18" />
            </button>
          </div>
        </div>
      </div>

      <!-- What the library has to say: one line each, above the files -->
      <div class="shrink-0 text-[13.5px] leading-5" aria-live="polite">
        <p v-if="pasteToast" class="notice bg-st-info-tint text-st-info">
          Pasted image detected — uploading…
        </p>
        <div v-if="uploadError" class="notice bg-st-danger-tint text-st-danger">
          <span class="flex-1">{{ uploadError }}</span>
          <button
            type="button"
            class="cursor-pointer font-semibold underline"
            @click="uploadError = null"
          >
            Dismiss
          </button>
        </div>
        <div v-if="transcodeTimeout" class="notice bg-st-warning-tint text-st-warning">
          <span class="flex-1"
            >The video is stored and still being converted. It is in the list below, and you can use
            it already: readers can play it once it is ready.</span
          >
          <button
            type="button"
            class="cursor-pointer font-semibold underline"
            @click="transcodeTimeout = false"
          >
            Dismiss
          </button>
        </div>
        <div v-if="inUseTarget" class="notice bg-st-warning-tint text-b-ink">
          <div class="min-w-0 flex-1">
            <p class="font-semibold">
              {{
                mayForce ? 'This file is in use:' : "This file is in use, so it can't be deleted:"
              }}
            </p>
            <p>
              {{
                [...inUseTutorials.map(t => t.title || 'Untitled'), ...inUsePlaces].join(', ') ||
                'a tutorial that was deleted'
              }}
            </p>
          </div>
          <button type="button" class="btn btn-sm" @click="forgetInUse">Cancel</button>
          <button
            v-if="mayForce"
            type="button"
            class="btn btn-sm btn-danger"
            :disabled="deleting"
            @click="forceDelete"
          >
            Delete anyway
          </button>
        </div>
        <div v-if="uploadPhase !== 'idle'" class="notice border-b border-b-border">
          <div class="min-w-0 flex-1">
            <div class="flex justify-between gap-4">
              <span class="truncate font-medium">{{ uploadFileName }}</span>
              <span class="shrink-0 font-mono text-[12.5px] text-b-muted">{{
                uploadPhase === 'sending' ? `${uploadProgress}%` : 'Processing…'
              }}</span>
            </div>
            <VProgressLinear
              class="mt-1.5"
              color="primary"
              height="4"
              rounded
              aria-label="Upload"
              :model-value="uploadProgress"
              :indeterminate="uploadPhase === 'processing'"
            />
          </div>
          <button
            v-if="uploadPhase === 'sending'"
            type="button"
            class="btn btn-sm"
            title="Cancel upload"
            @click="cancelUpload()"
          >
            Cancel
          </button>
        </div>
      </div>

      <div class="flex min-h-0 flex-1">
        <div
          ref="galleryEl"
          class="relative min-w-0 flex-1 overflow-y-auto px-5 py-4"
          :class="detailAsset && 'max-md:hidden'"
          role="group"
          aria-label="Files"
          @dragenter="onDragEnter"
          @dragleave="onDragLeave"
          @dragover="onDragOver"
          @drop="onDrop"
          @keydown="onKeydown"
        >
          <div
            v-if="isDragging"
            class="pointer-events-none absolute inset-3 z-20 grid place-items-center rounded-brand border-2 border-dashed border-brand bg-b-card/95"
          >
            <p class="text-[15px] font-semibold">Drop files to upload</p>
          </div>

          <div
            v-if="loading && !assets.length"
            class="grid grid-cols-[repeat(auto-fill,minmax(150px,1fr))] gap-3"
            aria-hidden="true"
          >
            <div v-for="n in 8" :key="n" class="skeleton h-40" />
          </div>
          <div
            v-else-if="failed"
            role="alert"
            class="grid min-h-60 place-content-center justify-items-center gap-3 text-[14px]"
          >
            <p class="font-medium">Could not load the library</p>
            <button type="button" class="btn" @click="_fetchCurrent">Try again</button>
          </div>
          <div
            v-else-if="!displayList.length"
            class="grid min-h-60 place-content-center text-center text-[14px] leading-6"
          >
            <p class="font-medium">Nothing here yet</p>
            <p class="text-b-muted">{{ emptyMessage }}</p>
          </div>
          <component
            :is="viewMode === 'grid' ? PickerGrid : PickerList"
            v-else
            :assets="displayList"
            :chosen="isChosen"
            :current="currentValue"
            :asking="deleteTarget"
            :deleting="deleting"
            @open="onOpen"
            @choose="onDblClick"
            @focus="(i: number) => (focusIndex = i)"
            @ask="(id: string | null) => (deleteTarget = id)"
            @delete="confirmDelete"
          />

          <div v-if="hasMore" class="mt-4 flex items-center justify-center gap-3">
            <button type="button" class="btn btn-sm" :disabled="loading" @click="loadMore">
              Load more
            </button>
            <span class="font-mono text-[12.5px] text-b-muted"
              >{{ assets.length }} of {{ total }}</span
            >
          </div>
        </div>

        <PickerDetail
          v-if="detailAsset"
          :asset="detailAsset"
          :retrying="retrying"
          :can-use="!browseOnly"
          :save-alt="saveAltText"
          @close="detailAsset = null"
          @retry="onRetry"
          @use="useDetail"
        />
      </div>

      <div
        class="flex shrink-0 items-center justify-between gap-4 border-t border-b-border px-5 py-3"
      >
        <p class="text-[13px] text-b-muted">
          {{ assets.length }}{{ hasMore ? ` of ${total}` : '' }}
          {{ total === 1 ? 'asset' : 'assets' }}
          <template v-if="!browseOnly && multiple && multiSelected.size > 0"
            >· <strong class="text-b-ink">{{ multiSelected.size }} selected</strong></template
          >
          <template v-else-if="!browseOnly && !multiple && selected"
            >· <strong class="text-b-ink">1 selected</strong></template
          >
        </p>
        <div class="flex gap-2">
          <button type="button" class="btn" @click="close">
            {{ browseOnly ? 'Close' : 'Cancel' }}
          </button>
          <button
            v-if="!browseOnly && multiple"
            type="button"
            class="btn btn-primary"
            :disabled="multiSelected.size === 0"
            @click="confirm"
          >
            Add {{ multiSelected.size > 0 ? multiSelected.size : '' }} image{{
              multiSelected.size !== 1 ? 's' : ''
            }}
          </button>
          <button
            v-else-if="!browseOnly"
            type="button"
            class="btn btn-primary"
            :disabled="!selected"
            @click="confirm"
          >
            Select
          </button>
        </div>
      </div>
    </VCard>
  </VDialog>
</template>

<style scoped>
.notice {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 20px;
}
</style>
