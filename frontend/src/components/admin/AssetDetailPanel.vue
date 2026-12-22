<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { type Asset, fmtSize, fmtAge, mediaUrl } from '@/composables/useAssets'
import api from '@/composables/useApi'

const SVG: Record<string, string> = {
  close: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>`,
  chevron_left: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="15 18 9 12 15 6"/></svg>`,
  chevron_right: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 18 15 12 9 6"/></svg>`,
  copy: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>`,
  check: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>`,
  edit: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>`,
  delete: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/></svg>`,
  open_in_new: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>`,
  video_file: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><polygon points="10 11 10 17 15 14"/></svg>`,
  pdf_file: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>`,
  tag: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20.59 13.41l-7.17 7.17a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z"/><line x1="7" y1="7" x2="7.01" y2="7"/></svg>`,
  add: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>`,
  chevron_down: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"/></svg>`,
  spinner: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-6.219-8.56"/></svg>`,
  article: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>`,
  crosshair: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="22" y1="12" x2="18" y2="12"/><line x1="6" y1="12" x2="2" y2="12"/><line x1="12" y1="6" x2="12" y2="2"/><line x1="12" y1="22" x2="12" y2="18"/></svg>`,
}

const props = defineProps<{
  asset: Asset
  hasPrev: boolean
  hasNext: boolean
}>()

const emit = defineEmits<{
  close: []
  prev: []
  next: []
  patch: [
    id: string,
    data: {
      alt_text?: string
      original_name?: string
      focal_x?: number
      focal_y?: number
      purpose?: string
    },
  ]
  delete: [asset: Asset]
  'add-tag': [id: string, tag: string]
  'remove-tag': [id: string, tag: string]
}>()

// ── Edit state ─────────────────────────────────────────────────────────────

const editingField = ref<'name' | 'alt' | null>(null)
const nameDraft = ref('')
const altDraft = ref('')
const copyDone = ref(false)
const saving = ref(false)

// Tags
const tagInput = ref('')
const tagInputRef = ref<HTMLInputElement | null>(null)
const addingTag = ref(false)

function commitTag() {
  const t = tagInput.value.trim().toLowerCase().replace(/\s+/g, '-')
  if (!t) {
    addingTag.value = false
    tagInput.value = ''
    return
  }
  const existing = props.asset.tags ?? []
  if (!existing.includes(t)) {
    emit('add-tag', props.asset.id, t)
  }
  tagInput.value = ''
  addingTag.value = false
}

function onTagKeydown(e: KeyboardEvent) {
  if (e.key === 'Enter') {
    e.preventDefault()
    commitTag()
  }
  if (e.key === 'Escape') {
    e.preventDefault()
    addingTag.value = false
    tagInput.value = ''
  }
  if (e.key === ',') {
    e.preventDefault()
    commitTag()
  }
}

watch(
  () => props.asset,
  () => {
    editingField.value = null
    nameDraft.value = props.asset.original_name
    altDraft.value = props.asset.alt_text ?? ''
  },
  { immediate: true },
)

// ── Media src helpers ──────────────────────────────────────────────────────

const mediaSrc = computed(() => mediaUrl(props.asset.id))

const thumbSrc = computed(() =>
  props.asset.asset_type === 'video' && props.asset.thumbnail_path
    ? mediaUrl(props.asset.id, 'thumbnail')
    : null,
)

// ── Copy URL ───────────────────────────────────────────────────────────────

async function copyUrl() {
  const url = window.location.origin + `/media/${props.asset.id}`
  await navigator.clipboard.writeText(url)
  copyDone.value = true
  setTimeout(() => {
    copyDone.value = false
  }, 2000)
}

// ── Save edits ─────────────────────────────────────────────────────────────

async function commitName() {
  const trimmed = nameDraft.value.trim()
  if (!trimmed || trimmed === props.asset.original_name) {
    editingField.value = null
    return
  }
  saving.value = true
  try {
    await new Promise<void>(resolve => {
      emit('patch', props.asset.id, { original_name: trimmed })
      setTimeout(resolve, 300)
    })
  } finally {
    saving.value = false
    editingField.value = null
  }
}

async function commitAlt() {
  const trimmed = altDraft.value.trim()
  if (trimmed === (props.asset.alt_text ?? '')) {
    editingField.value = null
    return
  }
  saving.value = true
  try {
    await new Promise<void>(resolve => {
      emit('patch', props.asset.id, { alt_text: trimmed })
      setTimeout(resolve, 300)
    })
  } finally {
    saving.value = false
    editingField.value = null
  }
}

// ── Keyboard navigation ────────────────────────────────────────────────────

function onKey(e: KeyboardEvent) {
  if (editingField.value || addingTag.value) return
  if (e.key === 'Escape') emit('close')
  if (e.key === 'ArrowLeft' && props.hasPrev) emit('prev')
  if (e.key === 'ArrowRight' && props.hasNext) emit('next')
}

onMounted(() => window.addEventListener('keydown', onKey))
onUnmounted(() => window.removeEventListener('keydown', onKey))

// ── Status helpers ─────────────────────────────────────────────────────────

function statusLabel(asset: Asset): string {
  if (asset.asset_type !== 'video') return '—'
  const map: Record<string, string> = {
    n_a: '—',
    pending: 'Queued',
    processing: 'Transcoding',
    ready: 'Ready',
    failed: 'Failed',
  }
  return map[asset.transcode_status] ?? asset.transcode_status
}

function statusCls(asset: Asset): string {
  const map: Record<string, string> = {
    pending: 'text-amber-600',
    processing: 'text-blue-600',
    ready: 'text-green-600',
    failed: 'text-red-500',
  }
  return map[asset.transcode_status] ?? 'text-gray-400'
}

// ── Used-in refs ───────────────────────────────────────────────────────────

interface TutorialRef {
  tutorial_id: string
  title: string
  slug: string
  status: string
}

const refsOpen = ref(false)
const refsLoading = ref(false)
const refs = ref<TutorialRef[]>([])
const refsFetched = ref<string | null>(null) // asset id of last fetch

async function toggleRefs() {
  if (!props.asset.ref_count) return
  refsOpen.value = !refsOpen.value
  if (refsOpen.value && refsFetched.value !== props.asset.id) {
    refsLoading.value = true
    try {
      const res = await api.get(`/assets/${props.asset.id}/refs`)
      refs.value = res.data.refs
      refsFetched.value = props.asset.id
    } catch {
      refs.value = []
    } finally {
      refsLoading.value = false
    }
  }
}

// Reset refs state when asset changes
watch(
  () => props.asset.id,
  () => {
    refsOpen.value = false
    refs.value = []
    refsFetched.value = null
  },
)

// ── Focal point ────────────────────────────────────────────────────────────

const focalContainerRef = ref<HTMLElement | null>(null)
const isDraggingFocal = ref(false)

// Live drag position — starts from asset value, updated while dragging
const focalX = computed(() => props.asset.focal_x ?? 0.5)
const focalY = computed(() => props.asset.focal_y ?? 0.5)
const focalDraftX = ref(0.5)
const focalDraftY = ref(0.5)

watch(
  [focalX, focalY],
  ([x, y]) => {
    focalDraftX.value = x
    focalDraftY.value = y
  },
  { immediate: true },
)

function focalPosFromEvent(e: MouseEvent | TouchEvent) {
  const el = focalContainerRef.value
  if (!el) return
  const rect = el.getBoundingClientRect()
  const clientX = 'touches' in e ? e.touches[0].clientX : e.clientX
  const clientY = 'touches' in e ? e.touches[0].clientY : e.clientY
  focalDraftX.value = Math.min(1, Math.max(0, (clientX - rect.left) / rect.width))
  focalDraftY.value = Math.min(1, Math.max(0, (clientY - rect.top) / rect.height))
}

function onFocalPointerDown(e: MouseEvent | TouchEvent) {
  isDraggingFocal.value = true
  focalPosFromEvent(e)
  window.addEventListener('mousemove', onFocalMove)
  window.addEventListener('touchmove', onFocalMove)
  window.addEventListener('mouseup', onFocalUp)
  window.addEventListener('touchend', onFocalUp)
}

function onFocalMove(e: MouseEvent | TouchEvent) {
  if (!isDraggingFocal.value) return
  focalPosFromEvent(e)
}

function onFocalUp() {
  if (!isDraggingFocal.value) return
  isDraggingFocal.value = false
  window.removeEventListener('mousemove', onFocalMove)
  window.removeEventListener('touchmove', onFocalMove)
  window.removeEventListener('mouseup', onFocalUp)
  window.removeEventListener('touchend', onFocalUp)
  // Only save if value actually changed (1 decimal place precision)
  const rx = Math.round(focalDraftX.value * 100) / 100
  const ry = Math.round(focalDraftY.value * 100) / 100
  if (rx !== Math.round(focalX.value * 100) / 100 || ry !== Math.round(focalY.value * 100) / 100) {
    emit('patch', props.asset.id, { focal_x: rx, focal_y: ry })
  }
}

// Clean up listeners if panel is destroyed mid-drag
onUnmounted(() => {
  window.removeEventListener('mousemove', onFocalMove)
  window.removeEventListener('touchmove', onFocalMove)
  window.removeEventListener('mouseup', onFocalUp)
  window.removeEventListener('touchend', onFocalUp)
})
</script>

<template>
  <!-- Backdrop -->
  <div class="fixed inset-0 z-50 bg-black/70 flex" @click.self="emit('close')">
    <!-- Panel -->
    <div
      class="m-auto w-full max-w-5xl h-[90vh] bg-white rounded-2xl shadow-2xl overflow-hidden flex flex-col"
    >
      <!-- ── Header bar ────────────────────────────────────────────────────── -->
      <div class="h-12 border-b border-gray-100 flex items-center px-4 gap-2 shrink-0">
        <!-- Prev / Next -->
        <button
          class="p-1.5 rounded-lg text-gray-400 hover:text-gray-700 hover:bg-gray-100 transition-colors disabled:opacity-30"
          :disabled="!hasPrev"
          title="Previous (←)"
          @click="emit('prev')"
        >
          <span class="w-4 h-4 flex items-center" v-html="SVG.chevron_left"></span>
        </button>
        <button
          class="p-1.5 rounded-lg text-gray-400 hover:text-gray-700 hover:bg-gray-100 transition-colors disabled:opacity-30"
          :disabled="!hasNext"
          title="Next (→)"
          @click="emit('next')"
        >
          <span class="w-4 h-4 flex items-center" v-html="SVG.chevron_right"></span>
        </button>

        <span class="text-xs text-gray-300 font-medium mx-1">|</span>

        <!-- Filename (editable) -->
        <div class="flex-1 min-w-0 flex items-center gap-1.5">
          <template v-if="editingField === 'name'">
            <input
              v-model="nameDraft"
              class="flex-1 text-sm font-medium text-gray-800 border border-blue-300 rounded px-2 py-0.5 outline-none"
              maxlength="255"
              @blur="commitName"
              @keydown.enter.prevent="commitName"
              @keydown.escape.prevent="
                () => {
                  editingField = null
                  nameDraft = asset.original_name
                }
              "
              autofocus
            />
          </template>
          <template v-else>
            <p class="text-sm font-medium text-gray-800 truncate" :title="asset.original_name">
              {{ asset.original_name }}
            </p>
            <button
              class="p-0.5 text-gray-300 hover:text-blue-500 transition-colors shrink-0"
              title="Rename"
              @click="
                () => {
                  editingField = 'name'
                  nameDraft = asset.original_name
                }
              "
            >
              <span class="w-3.5 h-3.5 flex items-center" v-html="SVG.edit"></span>
            </button>
          </template>
        </div>

        <!-- Actions -->
        <a
          :href="mediaUrl(asset.id)"
          target="_blank"
          rel="noopener"
          class="p-1.5 rounded-lg text-gray-400 hover:text-gray-700 hover:bg-gray-100 transition-colors"
          title="Open original"
        >
          <span class="w-4 h-4 flex items-center" v-html="SVG.open_in_new"></span>
        </a>
        <button
          class="p-1.5 rounded-lg transition-colors"
          :class="
            copyDone
              ? 'text-green-600 bg-green-50'
              : 'text-gray-400 hover:text-gray-700 hover:bg-gray-100'
          "
          title="Copy URL"
          @click="copyUrl"
        >
          <span class="w-4 h-4 flex items-center" v-html="copyDone ? SVG.check : SVG.copy"></span>
        </button>
        <button
          class="p-1.5 rounded-lg text-gray-400 hover:text-red-500 hover:bg-red-50 transition-colors"
          title="Delete"
          @click="emit('delete', asset)"
        >
          <span class="w-4 h-4 flex items-center" v-html="SVG.delete"></span>
        </button>
        <button
          class="p-1.5 rounded-lg text-gray-400 hover:text-gray-700 hover:bg-gray-100 transition-colors ml-1"
          title="Close (Esc)"
          @click="emit('close')"
        >
          <span class="w-4 h-4 flex items-center" v-html="SVG.close"></span>
        </button>
      </div>

      <!-- ── Body: media left + metadata right ────────────────────────────── -->
      <div class="flex-1 flex min-h-0">
        <!-- Left: media preview -->
        <div
          class="flex-1 min-w-0 flex items-center justify-center relative overflow-hidden"
          :class="asset.asset_type === 'pdf' ? 'bg-white' : 'bg-gray-950 p-4'"
        >
          <!-- Image -->
          <img
            v-if="asset.asset_type === 'image'"
            :src="mediaUrl(asset.id)"
            :alt="asset.alt_text || asset.original_name"
            class="max-w-full max-h-full object-contain rounded-lg shadow-lg"
          />

          <!-- Video -->
          <video
            v-else-if="
              asset.asset_type === 'video' &&
              (asset.transcode_status === 'ready' || asset.transcode_status === 'n_a')
            "
            :src="mediaSrc"
            :poster="thumbSrc ?? undefined"
            controls
            class="max-w-full max-h-full rounded-lg shadow-lg"
          ></video>

          <!-- Video not ready -->
          <div
            v-else-if="asset.asset_type === 'video'"
            class="flex flex-col items-center gap-3 text-gray-500"
          >
            <span class="w-12 h-12 flex items-center opacity-30" v-html="SVG.video_file"></span>
            <p class="text-sm">
              {{
                asset.transcode_status === 'processing'
                  ? `Transcoding… ${asset.transcode_progress ?? 0}%`
                  : asset.transcode_status === 'pending'
                    ? 'Queued for transcode'
                    : 'Transcode failed'
              }}
            </p>
          </div>

          <!-- PDF inline viewer -->
          <div
            v-else-if="asset.asset_type === 'pdf'"
            class="absolute inset-0 flex flex-col bg-white"
          >
            <object :data="mediaUrl(asset.id)" type="application/pdf" class="flex-1 w-full">
              <!-- Fallback for browsers that can't embed PDFs (mobile, etc.) -->
              <div
                class="flex-1 flex flex-col items-center justify-center gap-4 p-8 text-gray-500 h-full"
              >
                <span class="w-14 h-14 flex items-center opacity-20" v-html="SVG.pdf_file"></span>
                <p class="text-sm text-center">Your browser can't preview PDFs inline.</p>
                <a
                  :href="mediaUrl(asset.id)"
                  download
                  class="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium bg-gray-900 text-white hover:bg-gray-700 transition-colors"
                >
                  <span class="w-4 h-4 flex items-center" v-html="SVG.open_in_new"></span>
                  Download PDF
                </a>
              </div>
            </object>
          </div>
        </div>

        <!-- Right: metadata panel -->
        <div class="w-72 shrink-0 border-l border-gray-100 overflow-y-auto bg-white">
          <div class="p-5 space-y-5">
            <!-- File info -->
            <section>
              <p class="text-[10px] font-semibold text-gray-400 uppercase tracking-widest mb-2">
                File info
              </p>
              <dl class="space-y-1.5">
                <div class="flex justify-between items-baseline gap-2">
                  <dt class="text-xs text-gray-400 shrink-0">Type</dt>
                  <dd class="text-xs font-medium text-gray-700 text-right">
                    {{ asset.mime_type }}
                  </dd>
                </div>
                <div class="flex justify-between items-baseline gap-2">
                  <dt class="text-xs text-gray-400 shrink-0">Size</dt>
                  <dd class="text-xs font-medium text-gray-700 text-right">
                    {{ fmtSize(asset.size_bytes) }}
                    <template v-if="asset.optimized_size_bytes">
                      → {{ fmtSize(asset.optimized_size_bytes) }}
                    </template>
                  </dd>
                </div>
                <div class="flex justify-between items-baseline gap-2">
                  <dt class="text-xs text-gray-400 shrink-0">Uploaded</dt>
                  <dd class="text-xs font-medium text-gray-700 text-right">
                    {{ fmtAge(asset.uploaded_at) }}
                  </dd>
                </div>
                <div
                  v-if="asset.image_width && asset.image_height"
                  class="flex justify-between items-baseline gap-2"
                >
                  <dt class="text-xs text-gray-400 shrink-0">Dimensions</dt>
                  <dd class="text-xs font-medium text-gray-700 text-right tabular-nums">
                    {{ asset.image_width }}×{{ asset.image_height }}
                  </dd>
                </div>
                <div
                  v-if="asset.ref_count !== undefined"
                  class="flex justify-between items-start gap-2"
                >
                  <dt class="text-xs text-gray-400 shrink-0 mt-0.5">Used in</dt>
                  <dd class="text-right min-w-0">
                    <!-- Clickable toggle when there are refs -->
                    <button
                      v-if="asset.ref_count"
                      class="flex items-center gap-1 text-xs font-medium text-blue-600 hover:text-blue-800 transition-colors"
                      @click="toggleRefs"
                    >
                      {{ asset.ref_count }} tutorial{{ asset.ref_count !== 1 ? 's' : '' }}
                      <span
                        class="w-3 h-3 flex items-center transition-transform duration-200"
                        :class="refsOpen ? 'rotate-180' : ''"
                        v-html="SVG.chevron_down"
                      ></span>
                    </button>
                    <span v-else class="text-xs text-gray-400">Not used</span>
                  </dd>
                </div>
                <!-- Expanded refs list -->
                <div v-if="refsOpen" class="mt-1 -mx-1">
                  <div
                    v-if="refsLoading"
                    class="flex items-center gap-1.5 px-1 py-2 text-xs text-gray-400"
                  >
                    <span
                      class="w-3 h-3 flex items-center animate-spin"
                      v-html="SVG.spinner"
                    ></span>
                    Loading…
                  </div>
                  <div v-else class="space-y-1">
                    <a
                      v-for="ref in refs"
                      :key="ref.tutorial_id"
                      :href="`/admin/tutorials/${ref.tutorial_id}`"
                      target="_blank"
                      rel="noopener"
                      class="flex items-center gap-2 px-2 py-1.5 rounded-lg bg-gray-50 hover:bg-blue-50 hover:text-blue-700 text-gray-700 transition-colors group"
                    >
                      <span
                        class="w-3 h-3 flex items-center text-gray-400 group-hover:text-blue-500 shrink-0"
                        v-html="SVG.article"
                      ></span>
                      <span class="flex-1 min-w-0">
                        <span class="text-xs font-medium truncate block">{{ ref.title }}</span>
                        <span class="text-[10px] text-gray-400 truncate block"
                          >/{{ ref.slug }}</span
                        >
                      </span>
                      <span
                        class="text-[9px] font-semibold px-1.5 py-0.5 rounded shrink-0"
                        :class="
                          ref.status === 'published'
                            ? 'bg-green-100 text-green-700'
                            : 'bg-gray-100 text-gray-500'
                        "
                        >{{ ref.status }}</span
                      >
                      <span
                        class="w-3 h-3 flex items-center text-gray-300 group-hover:text-blue-400 shrink-0"
                        v-html="SVG.open_in_new"
                      ></span>
                    </a>
                  </div>
                </div>
                <!-- Purpose -->
                <div class="flex justify-between items-center gap-2">
                  <dt class="text-xs text-gray-400 shrink-0">Purpose</dt>
                  <dd>
                    <select
                      :value="asset.purpose ?? 'general'"
                      class="text-xs border border-gray-200 rounded px-1.5 py-0.5 bg-white outline-none focus:border-blue-400 cursor-pointer text-gray-700"
                      @change="
                        emit('patch', asset.id, {
                          purpose: ($event.target as HTMLSelectElement).value,
                        })
                      "
                    >
                      <option value="general">General</option>
                      <option value="product">Product</option>
                      <option value="tutorial">Tutorial</option>
                    </select>
                  </dd>
                </div>
                <div
                  v-if="asset.asset_type === 'video'"
                  class="flex justify-between items-baseline gap-2"
                >
                  <dt class="text-xs text-gray-400 shrink-0">Transcode</dt>
                  <dd class="text-xs font-medium text-right" :class="statusCls(asset)">
                    {{ statusLabel(asset) }}
                  </dd>
                </div>
              </dl>
            </section>

            <!-- Public URL -->
            <section>
              <p class="text-[10px] font-semibold text-gray-400 uppercase tracking-widest mb-2">
                Public URL
              </p>
              <div
                class="flex items-center gap-1.5 bg-gray-50 rounded-lg px-2 py-1.5 border border-gray-100"
              >
                <code class="text-[10px] text-gray-600 flex-1 truncate">/media/{{ asset.id }}</code>
                <button
                  class="shrink-0 transition-colors"
                  :class="copyDone ? 'text-green-500' : 'text-gray-400 hover:text-blue-500'"
                  @click="copyUrl"
                >
                  <span
                    class="w-3.5 h-3.5 flex items-center"
                    v-html="copyDone ? SVG.check : SVG.copy"
                  ></span>
                </button>
              </div>
            </section>

            <!-- Alt text (images only) -->
            <section v-if="asset.asset_type === 'image'">
              <p class="text-[10px] font-semibold text-gray-400 uppercase tracking-widest mb-2">
                Alt text
              </p>
              <template v-if="editingField === 'alt'">
                <textarea
                  v-model="altDraft"
                  rows="3"
                  class="w-full text-xs border border-blue-300 rounded-lg px-2.5 py-2 outline-none resize-none bg-white"
                  placeholder="Describe the image for screen readers…"
                  maxlength="500"
                  @blur="commitAlt"
                  @keydown.escape.prevent="
                    () => {
                      editingField = null
                      altDraft = asset.alt_text ?? ''
                    }
                  "
                ></textarea>
                <p class="text-[10px] text-gray-400 mt-1">Enter or click away to save</p>
              </template>
              <template v-else>
                <button
                  class="w-full text-left text-xs text-gray-600 bg-gray-50 hover:bg-gray-100 rounded-lg px-2.5 py-2 border border-gray-100 transition-colors flex items-start gap-1.5 group"
                  @click="
                    () => {
                      editingField = 'alt'
                      altDraft = asset.alt_text ?? ''
                    }
                  "
                >
                  <span class="flex-1 text-gray-500 italic" v-if="!asset.alt_text"
                    >Add alt text…</span
                  >
                  <span class="flex-1" v-else>{{ asset.alt_text }}</span>
                  <span
                    class="w-3.5 h-3.5 flex items-center text-gray-300 group-hover:text-blue-400 shrink-0 mt-0.5"
                    v-html="SVG.edit"
                  ></span>
                </button>
              </template>
            </section>

            <!-- Focal point (images only) -->
            <section v-if="asset.asset_type === 'image'">
              <div class="flex items-center justify-between mb-2">
                <p class="text-[10px] font-semibold text-gray-400 uppercase tracking-widest">
                  Focal point
                </p>
                <span class="text-[10px] text-gray-400 tabular-nums">
                  {{ Math.round(focalDraftX * 100) }}% {{ Math.round(focalDraftY * 100) }}%
                </span>
              </div>
              <!-- Drag target: image with crosshair dot -->
              <div
                ref="focalContainerRef"
                class="relative w-full rounded-lg overflow-hidden border border-gray-200 select-none"
                style="aspect-ratio: 16/9; cursor: crosshair"
                @mousedown="onFocalPointerDown"
                @touchstart.prevent="onFocalPointerDown"
              >
                <img
                  :src="mediaUrl(asset.id, 'thumbnail')"
                  :alt="asset.original_name"
                  class="w-full h-full object-cover pointer-events-none"
                  draggable="false"
                />
                <!-- Rule-of-thirds grid overlay -->
                <svg
                  class="absolute inset-0 w-full h-full pointer-events-none opacity-20"
                  xmlns="http://www.w3.org/2000/svg"
                >
                  <line x1="33.3%" y1="0" x2="33.3%" y2="100%" stroke="white" stroke-width="1" />
                  <line x1="66.6%" y1="0" x2="66.6%" y2="100%" stroke="white" stroke-width="1" />
                  <line x1="0" y1="33.3%" x2="100%" y2="33.3%" stroke="white" stroke-width="1" />
                  <line x1="0" y1="66.6%" x2="100%" y2="66.6%" stroke="white" stroke-width="1" />
                </svg>
                <!-- Crosshair dot -->
                <div
                  class="absolute w-5 h-5 -translate-x-1/2 -translate-y-1/2 pointer-events-none"
                  :style="{ left: `${focalDraftX * 100}%`, top: `${focalDraftY * 100}%` }"
                >
                  <div
                    class="w-full h-full rounded-full border-2 border-white shadow-md"
                    :class="isDraggingFocal ? 'bg-blue-500/80 scale-125' : 'bg-blue-600/70'"
                    style="
                      transition:
                        transform 0.1s,
                        background-color 0.1s;
                    "
                  ></div>
                </div>
              </div>
              <p class="text-[10px] text-gray-400 mt-1.5">
                Click or drag to set the crop anchor used by hero and card blocks.
              </p>
            </section>

            <!-- Tags -->
            <section>
              <p class="text-[10px] font-semibold text-gray-400 uppercase tracking-widest mb-2">
                Tags
              </p>
              <div class="flex flex-wrap gap-1.5">
                <!-- Existing tag chips -->
                <span
                  v-for="tag in asset.tags ?? []"
                  :key="tag"
                  class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-medium bg-blue-50 text-blue-700 border border-blue-200 group"
                >
                  {{ tag }}
                  <button
                    class="w-3 h-3 flex items-center text-blue-400 hover:text-red-500 transition-colors opacity-0 group-hover:opacity-100"
                    :title="`Remove tag '${tag}'`"
                    @click="emit('remove-tag', asset.id, tag)"
                  >
                    <span v-html="SVG.close"></span>
                  </button>
                </span>

                <!-- Add tag input -->
                <template v-if="addingTag">
                  <input
                    ref="tagInputRef"
                    v-model="tagInput"
                    class="px-2 py-0.5 rounded-full text-[10px] border border-blue-300 outline-none bg-white w-24"
                    placeholder="tag name…"
                    maxlength="64"
                    autofocus
                    @blur="commitTag"
                    @keydown="onTagKeydown"
                  />
                </template>

                <!-- Add button -->
                <button
                  v-if="!addingTag"
                  class="inline-flex items-center gap-0.5 px-2 py-0.5 rounded-full text-[10px] font-medium border border-dashed border-gray-300 text-gray-400 hover:border-blue-400 hover:text-blue-500 transition-colors"
                  @click="
                    () => {
                      addingTag = true
                      $nextTick(() => tagInputRef?.focus())
                    }
                  "
                >
                  <span class="w-3 h-3 flex items-center" v-html="SVG.add"></span>
                  Add tag
                </button>
              </div>
              <p class="text-[10px] text-gray-400 mt-1.5">
                Enter or comma to confirm · lowercase, hyphenated
              </p>
            </section>

            <!-- Filename -->
            <section>
              <p class="text-[10px] font-semibold text-gray-400 uppercase tracking-widest mb-2">
                Filename (stored)
              </p>
              <p class="text-[10px] text-gray-400 font-mono break-all">{{ asset.filename }}</p>
            </section>

            <!-- Asset ID -->
            <section>
              <p class="text-[10px] font-semibold text-gray-400 uppercase tracking-widest mb-2">
                Asset ID
              </p>
              <p class="text-[10px] text-gray-400 font-mono break-all">{{ asset.id }}</p>
            </section>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped></style>
