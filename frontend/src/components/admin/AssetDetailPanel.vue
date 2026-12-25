<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { type Asset, fmtSize, fmtAge, mediaUrl } from '@/composables/useAssets'
import api from '@/composables/useApi'
import StatusChip from '@/components/shared/StatusChip.vue'
import StatusDot from '@/components/shared/StatusDot.vue'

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
    e.stopPropagation() // or the panel closes too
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
  if (e.key === 'ArrowLeft' && props.hasPrev) emit('prev')
  if (e.key === 'ArrowRight' && props.hasNext) emit('next')
}

// The page removes this panel at once, so it gives the focus back itself.
const before = document.activeElement
onMounted(() => window.addEventListener('keydown', onKey))
onUnmounted(() => {
  window.removeEventListener('keydown', onKey)
  if (before instanceof HTMLElement && before.isConnected) before.focus({ preventScroll: true })
})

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

const STATUS_TONE: Record<string, 'ok' | 'warn' | 'bad' | 'info'> = {
  pending: 'warn',
  processing: 'info',
  ready: 'ok',
  failed: 'bad',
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
  <VDialog
    :model-value="true"
    max-width="1080"
    height="90dvh"
    aria-labelledby="asset-name"
    @update:model-value="emit('close')"
  >
    <VCard class="!flex h-full flex-col !text-b-ink">
      <div class="flex min-h-14 shrink-0 items-center gap-1 border-b border-b-border px-3">
        <button
          type="button"
          class="btn-icon"
          :disabled="!hasPrev"
          title="Previous (←)"
          aria-label="Previous"
          @click="emit('prev')"
        >
          <AppIcon icon="chevron-left-outline" size="20" />
        </button>
        <button
          type="button"
          class="btn-icon"
          :disabled="!hasNext"
          title="Next (→)"
          aria-label="Next"
          @click="emit('next')"
        >
          <AppIcon icon="chevron-right-outline" size="20" />
        </button>

        <!-- The name, changed where it stands -->
        <div class="mx-2 flex min-w-0 flex-1 items-center gap-1">
          <input
            v-if="editingField === 'name'"
            v-model="nameDraft"
            class="field field-sm"
            aria-label="Name"
            maxlength="255"
            autofocus
            @blur="commitName"
            @keydown.enter.prevent="commitName"
            @keydown.escape.prevent.stop="
              () => {
                editingField = null
                nameDraft = asset.original_name
              }
            "
          />
          <template v-else>
            <h2
              id="asset-name"
              class="truncate text-[15px] font-semibold"
              :title="asset.original_name"
            >
              {{ asset.original_name }}
            </h2>
            <button
              type="button"
              class="btn-icon"
              title="Rename"
              aria-label="Rename"
              @click="
                () => {
                  editingField = 'name'
                  nameDraft = asset.original_name
                }
              "
            >
              <AppIcon icon="edit-outline" size="16" />
            </button>
          </template>
        </div>

        <a
          :href="mediaUrl(asset.id)"
          target="_blank"
          rel="noopener"
          class="btn-icon"
          title="Open original"
          aria-label="Open original"
        >
          <AppIcon icon="open-in-new-outline" size="18" />
        </a>
        <button
          type="button"
          class="btn-icon hover:!text-st-danger"
          title="Delete"
          aria-label="Delete"
          @click="emit('delete', asset)"
        >
          <AppIcon icon="delete-outline" size="18" />
        </button>
        <button
          type="button"
          class="btn-icon"
          title="Close (Esc)"
          aria-label="Close"
          @click="emit('close')"
        >
          <AppIcon icon="close-outline" size="20" />
        </button>
      </div>

      <div class="flex min-h-0 flex-1 max-md:flex-col max-md:overflow-y-auto">
        <!-- The file -->
        <div
          class="relative grid min-w-0 flex-1 place-items-center overflow-hidden bg-b-surface2 max-md:h-[44dvh] max-md:flex-none"
          :class="asset.asset_type !== 'pdf' && 'p-4'"
        >
          <img
            v-if="asset.asset_type === 'image'"
            :src="mediaUrl(asset.id)"
            :alt="asset.alt_text || asset.original_name"
            class="absolute inset-4 m-auto max-h-[calc(100%-32px)] max-w-[calc(100%-32px)] object-contain"
          />
          <video
            v-else-if="
              asset.asset_type === 'video' &&
              (asset.transcode_status === 'ready' || asset.transcode_status === 'n_a')
            "
            :src="mediaSrc"
            :poster="thumbSrc ?? undefined"
            controls
            class="max-h-full max-w-full rounded-chip"
          />
          <div
            v-else-if="asset.asset_type === 'video'"
            class="flex flex-col items-center gap-3 text-b-ink2"
          >
            <AppIcon icon="video-file-outline" size="40" />
            <p class="text-[14px]" role="status">
              {{
                asset.transcode_status === 'processing'
                  ? `Transcoding… ${asset.transcode_progress ?? 0}%`
                  : asset.transcode_status === 'pending'
                    ? 'Queued for transcode'
                    : 'Transcode failed'
              }}
            </p>
          </div>
          <object
            v-else-if="asset.asset_type === 'pdf'"
            :data="mediaUrl(asset.id)"
            type="application/pdf"
            class="absolute inset-0 size-full"
          >
            <!-- For a browser that can't show a PDF in a page, as on many phones -->
            <div class="flex h-full flex-col items-center justify-center gap-4 p-8">
              <p class="text-center text-[14px] text-b-ink2">
                Your browser can't preview PDFs inline.
              </p>
              <a :href="mediaUrl(asset.id)" download class="btn">Download PDF</a>
            </div>
          </object>
        </div>

        <!-- What is known of it -->
        <div
          class="w-full shrink-0 space-y-6 border-b-border p-5 text-[13.5px] max-md:border-t md:w-80 md:overflow-y-auto md:border-l"
        >
          <section>
            <h3 class="part">File info</h3>
            <dl class="facts">
              <div>
                <dt>Type</dt>
                <dd class="font-mono text-[12px] break-all">{{ asset.mime_type }}</dd>
              </div>
              <div>
                <dt>Size</dt>
                <dd class="font-mono text-[12px]">
                  {{ fmtSize(asset.size_bytes) }}
                  <template v-if="asset.optimized_size_bytes">
                    → {{ fmtSize(asset.optimized_size_bytes) }}
                  </template>
                </dd>
              </div>
              <div>
                <dt>Uploaded</dt>
                <dd class="font-mono text-[12px]">{{ fmtAge(asset.uploaded_at) }}</dd>
              </div>
              <div v-if="asset.image_width && asset.image_height">
                <dt>Dimensions</dt>
                <dd class="font-mono text-[12px]">
                  {{ asset.image_width }}×{{ asset.image_height }}
                </dd>
              </div>
              <div v-if="asset.asset_type === 'video'">
                <dt>Transcode</dt>
                <dd>
                  <StatusDot
                    :tone="STATUS_TONE[asset.transcode_status] ?? 'off'"
                    :text="statusLabel(asset)"
                  />
                </dd>
              </div>
              <div v-if="asset.ref_count !== undefined">
                <dt>Used in</dt>
                <dd>
                  <button
                    v-if="asset.ref_count"
                    type="button"
                    class="inline-flex items-center gap-1 font-medium text-brand"
                    :aria-expanded="refsOpen"
                    @click="toggleRefs"
                  >
                    {{ asset.ref_count }} tutorial{{ asset.ref_count !== 1 ? 's' : '' }}
                    <AppIcon icon="expand-more" size="16" :class="refsOpen && 'rotate-180'" />
                  </button>
                  <span v-else class="text-b-muted">Not used</span>
                </dd>
              </div>
            </dl>
            <p v-if="refsOpen && refsLoading" class="mt-2 text-b-muted" role="status">Loading…</p>
            <ul v-else-if="refsOpen" class="panel mt-2 divide-y divide-b-border">
              <li v-for="ref in refs" :key="ref.tutorial_id">
                <a
                  :href="`/builder/${ref.tutorial_id}`"
                  target="_blank"
                  rel="noopener"
                  class="flex items-center gap-2 px-3 py-2 hover:bg-b-surface"
                >
                  <span class="min-w-0 flex-1">
                    <span class="block truncate font-medium">{{ ref.title }}</span>
                    <span class="block truncate font-mono text-[12px] text-b-muted"
                      >/{{ ref.slug }}</span
                    >
                  </span>
                  <StatusChip :status="ref.status" />
                </a>
              </li>
            </ul>
            <div class="mt-3">
              <label class="field-label" for="asset-purpose">Purpose</label>
              <select
                id="asset-purpose"
                :value="asset.purpose ?? 'general'"
                class="field field-sm"
                @change="
                  emit('patch', asset.id, { purpose: ($event.target as HTMLSelectElement).value })
                "
              >
                <option value="general">General</option>
                <option value="product">Product</option>
                <option value="tutorial">Tutorial</option>
              </select>
            </div>
          </section>

          <section>
            <h3 class="part">Public URL</h3>
            <div class="flex items-center gap-1 rounded-brand border border-b-border pl-3">
              <code class="min-w-0 flex-1 truncate font-mono text-[12px]"
                >/media/{{ asset.id }}</code
              >
              <button
                type="button"
                class="btn-icon"
                title="Copy URL"
                :aria-label="copyDone ? 'Copied' : 'Copy URL'"
                @click="copyUrl"
              >
                <AppIcon
                  :icon="copyDone ? 'check-outline' : 'content-copy-outline'"
                  size="16"
                  :class="copyDone && 'text-st-success'"
                />
              </button>
            </div>
          </section>

          <section v-if="asset.asset_type === 'image'">
            <h3 class="part">Alt text</h3>
            <template v-if="editingField === 'alt'">
              <textarea
                v-model="altDraft"
                rows="3"
                class="field resize-none"
                aria-label="Alt text"
                placeholder="Describe the image for screen readers…"
                maxlength="500"
                autofocus
                @blur="commitAlt"
                @keydown.escape.prevent.stop="
                  () => {
                    editingField = null
                    altDraft = asset.alt_text ?? ''
                  }
                "
              />
              <p class="mt-1 text-[12.5px] text-b-muted">Click away to save</p>
            </template>
            <button
              v-else
              type="button"
              class="flex w-full items-start gap-2 rounded-brand border border-b-border px-3 py-2 text-left hover:border-b-border2 hover:bg-b-surface"
              @click="
                () => {
                  editingField = 'alt'
                  altDraft = asset.alt_text ?? ''
                }
              "
            >
              <span class="flex-1" :class="!asset.alt_text && 'text-b-muted'">{{
                asset.alt_text || 'Add alt text…'
              }}</span>
              <AppIcon icon="edit-outline" size="16" class="mt-0.5 text-b-muted" />
            </button>
          </section>

          <section v-if="asset.asset_type === 'image'">
            <div class="flex items-baseline justify-between">
              <h3 class="part">Focal point</h3>
              <span class="count">
                {{ Math.round(focalDraftX * 100) }}% {{ Math.round(focalDraftY * 100) }}%
              </span>
            </div>
            <div
              ref="focalContainerRef"
              class="relative aspect-video w-full cursor-crosshair select-none overflow-hidden rounded-brand border border-b-border"
              @mousedown="onFocalPointerDown"
              @touchstart.prevent="onFocalPointerDown"
            >
              <img
                :src="mediaUrl(asset.id, 'thumbnail')"
                :alt="asset.original_name"
                class="pointer-events-none size-full object-cover"
                draggable="false"
              />
              <!-- White inside dark, so it shows on any picture -->
              <span
                class="focal pointer-events-none absolute size-6 -translate-x-1/2 -translate-y-1/2 rounded-full"
                :class="isDraggingFocal && 'scale-125'"
                :style="{ left: `${focalDraftX * 100}%`, top: `${focalDraftY * 100}%` }"
              />
            </div>
            <p class="mt-1.5 text-[12.5px] leading-[1.45] text-b-muted">
              Click or drag to set the crop anchor used by hero and card blocks.
            </p>
          </section>

          <section>
            <h3 class="part">Tags</h3>
            <div class="flex flex-wrap items-center gap-1.5">
              <span
                v-for="tag in asset.tags ?? []"
                :key="tag"
                class="inline-flex items-center rounded-chip border border-b-border2 pl-2 font-mono text-[12px]"
              >
                {{ tag }}
                <button
                  type="button"
                  class="grid size-6 place-items-center text-b-muted hover:text-st-danger"
                  :title="`Remove tag '${tag}'`"
                  :aria-label="`Remove tag '${tag}'`"
                  @click="emit('remove-tag', asset.id, tag)"
                >
                  <AppIcon icon="close-outline" size="14" />
                </button>
              </span>
              <input
                v-if="addingTag"
                ref="tagInputRef"
                v-model="tagInput"
                class="field field-sm !w-32 font-mono"
                aria-label="New tag"
                placeholder="tag name…"
                maxlength="64"
                @blur="commitTag"
                @keydown="onTagKeydown"
              />
              <button
                v-else
                type="button"
                class="btn btn-sm"
                @click="
                  () => {
                    addingTag = true
                    $nextTick(() => tagInputRef?.focus())
                  }
                "
              >
                <AppIcon icon="add-outline" size="15" /> Add tag
              </button>
            </div>
            <p class="mt-1.5 text-[12.5px] text-b-muted">
              Enter or comma to confirm · lowercase, hyphenated
            </p>
          </section>

          <section>
            <h3 class="part">Filename (stored)</h3>
            <p class="font-mono text-[12px] text-b-muted break-all">{{ asset.filename }}</p>
          </section>
          <section>
            <h3 class="part">Asset ID</h3>
            <p class="font-mono text-[12px] text-b-muted break-all">{{ asset.id }}</p>
          </section>
        </div>
      </div>
    </VCard>
  </VDialog>
</template>

<style scoped>
.part {
  margin-bottom: 6px;
  font-size: 13.5px;
  font-weight: 600;
}
.facts > div {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 16px;
  padding: 4px 0;
}
.facts dt {
  flex-shrink: 0;
  color: var(--b-muted);
}
.facts dd {
  text-align: right;
}
.focal {
  border: 2px solid white;
  box-shadow:
    0 0 0 1.5px rgb(0 0 0 / 0.65),
    inset 0 0 0 1.5px rgb(0 0 0 / 0.65);
  transition: transform 100ms ease-out;
}
</style>
