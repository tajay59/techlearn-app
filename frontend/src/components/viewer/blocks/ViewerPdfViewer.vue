<script setup lang="ts">
import { ref, shallowRef, computed, watch } from 'vue'
import { safeFile } from '@/utils/safeUrl'

// Vue turns an absent switch into "off"; these two are on unless turned off.
const props = withDefaults(
  defineProps<{
    assetId?: string
    src?: string
    initialPage?: number
    height?: string
    fillContainer?: boolean
    zoom?: number
    showToolbar?: boolean
    allowDownload?: boolean
    caption?: string
    bgOverride?: string
    wrapperPadding?: string
    wrapperPaddingTop?: string
    wrapperPaddingRight?: string
    wrapperPaddingBottom?: string
    wrapperPaddingLeft?: string
    wrapperMargin?: string
    wrapperMarginTop?: string
    wrapperMarginRight?: string
    wrapperMarginBottom?: string
    wrapperMarginLeft?: string
    borderWidth?: string
    borderStyle?: string
    borderColor?: string
    borderRadius?: string
  }>(),
  { showToolbar: true, allowDownload: true },
)

// ── PDF source ─────────────────────────────────────────────────────────────────

const pdfSrc = computed(() => {
  if (props.assetId) return `/media/${props.assetId}?variant=original`
  return safeFile(props.src) ?? '' // Security model TH-61
})

// ── State ──────────────────────────────────────────────────────────────────────

const currentPage = ref(props.initialPage ?? 1)
const pageCount = ref(0)
const isLoading = ref(false)
const hasError = ref(false)

// Sanitise: old blocks stored zoom:1 (should be 100), so treat any value <10 as 100
function sanitiseZoom(v: number | undefined) {
  return !v || v < 10 ? 100 : v
}
const localZoom = ref(sanitiseZoom(props.zoom))

// The viewer carries pdf.js (over 1 MB), so it is downloaded only where a PDF is
// shown. If that fails, the block says so and keeps its download link, and a
// change of PDF tries again.
const VuePdfEmbed = shallowRef<any>(null)

async function loadViewer() {
  if (VuePdfEmbed.value) return
  try {
    VuePdfEmbed.value = (await import('@/utils/pdfEmbed')).default
  } catch {
    onLoadError()
  }
}

watch(
  () => pdfSrc.value,
  () => {
    if (!pdfSrc.value) return
    loadViewer()
    currentPage.value = props.initialPage ?? 1
    pageCount.value = 0
    isLoading.value = true
    hasError.value = false
  },
  { immediate: true },
)

watch(
  () => props.zoom,
  v => {
    localZoom.value = sanitiseZoom(v)
  },
)

function onLoaded(pdf: any) {
  pageCount.value = pdf.numPages ?? 0
}

function onRendered() {
  isLoading.value = false
}

function onLoadError() {
  hasError.value = true
  isLoading.value = false
}

// ── Navigation / zoom ──────────────────────────────────────────────────────────

function prevPage() {
  if (currentPage.value > 1) currentPage.value--
}
function nextPage() {
  if (pageCount.value && currentPage.value < pageCount.value) currentPage.value++
}
function zoomOut() {
  localZoom.value = Math.max(25, Math.round(localZoom.value / 25) * 25 - 25)
}
function zoomIn() {
  localZoom.value = Math.min(400, Math.round(localZoom.value / 25) * 25 + 25)
}

// ── Computed ───────────────────────────────────────────────────────────────────

const containerHeight = computed(() => (props.fillContainer ? '100%' : props.height || '600px'))

const downloadUrl = computed(() => {
  if (props.assetId) return `/media/${props.assetId}?variant=original`
  return safeFile(props.src) ?? '' // Security model TH-61
})

// ── 3-layer wrapper styles ─────────────────────────────────────────────────────

const outerStyle = computed(() => {
  const s: Record<string, string> = {}
  if (props.wrapperMarginTop) s.marginTop = props.wrapperMarginTop
  if (props.wrapperMarginRight) s.marginRight = props.wrapperMarginRight
  if (props.wrapperMarginBottom) s.marginBottom = props.wrapperMarginBottom
  if (props.wrapperMarginLeft) s.marginLeft = props.wrapperMarginLeft
  if (props.wrapperMargin && !Object.keys(s).length) s.margin = props.wrapperMargin
  return s
})

const shellStyle = computed(() => {
  const s: Record<string, string> = {}
  if (props.bgOverride) s.backgroundColor = props.bgOverride
  if (props.borderWidth) {
    s.borderWidth = props.borderWidth
    s.borderStyle = props.borderStyle || 'solid'
    if (props.borderColor) s.borderColor = props.borderColor
  }
  if (props.borderRadius) s.borderRadius = props.borderRadius
  if (props.wrapperPaddingTop) s.paddingTop = props.wrapperPaddingTop
  if (props.wrapperPaddingRight) s.paddingRight = props.wrapperPaddingRight
  if (props.wrapperPaddingBottom) s.paddingBottom = props.wrapperPaddingBottom
  if (props.wrapperPaddingLeft) s.paddingLeft = props.wrapperPaddingLeft
  if (props.wrapperPadding && !s.paddingTop) s.padding = props.wrapperPadding
  return s
})
</script>

<template>
  <div :style="outerStyle">
    <div :style="shellStyle">
      <!-- Empty state -->
      <div
        v-if="!pdfSrc"
        class="flex flex-col items-center justify-center gap-2 bg-b-surface rounded-brand py-12"
      >
        <AppIcon icon="picture_as_pdf" size="48" class="text-st-danger" />
        <span class="text-xs text-b-muted">No PDF selected</span>
      </div>

      <template v-else>
        <!-- Toolbar -->
        <div
          v-if="showToolbar"
          class="flex items-center gap-1 rounded-t-brand border border-b-0 border-b-border bg-b-surface px-2 py-1"
        >
          <!-- Page navigation -->
          <button
            class="btn-icon"
            :disabled="currentPage <= 1 || isLoading"
            type="button"
            aria-label="Previous page"
            @click="prevPage"
          >
            <AppIcon icon="chevron_left" size="18" />
          </button>
          <span class="min-w-16 select-none text-center font-mono text-[12px] text-b-muted">
            {{ isLoading ? '…' : `${currentPage} / ${pageCount || '?'}` }}
          </span>
          <button
            class="btn-icon"
            :disabled="!pageCount || currentPage >= pageCount || isLoading"
            type="button"
            aria-label="Next page"
            @click="nextPage"
          >
            <AppIcon icon="chevron_right" size="18" />
          </button>

          <div class="w-px h-5 bg-b-surface2 mx-1" />

          <!-- Zoom -->
          <button
            class="btn-icon"
            :disabled="localZoom <= 25"
            type="button"
            aria-label="Zoom out"
            @click="zoomOut"
          >
            <AppIcon icon="remove" size="18" />
          </button>
          <span class="min-w-10 select-none text-center font-mono text-[12px] text-b-muted"
            >{{ localZoom }}%</span
          >
          <button
            class="btn-icon"
            :disabled="localZoom >= 400"
            type="button"
            aria-label="Zoom in"
            @click="zoomIn"
          >
            <AppIcon icon="add" size="18" />
          </button>

          <!-- Download -->
          <a
            v-if="allowDownload && downloadUrl"
            :href="downloadUrl"
            download
            class="btn-icon ml-auto"
            title="Download PDF"
            aria-label="Download PDF"
          >
            <AppIcon icon="download" size="18" />
          </a>
        </div>

        <!-- PDF content area -->
        <div
          tabindex="0"
          role="region"
          aria-label="PDF pages"
          class="relative overflow-auto border border-b-border bg-b-surface2"
          :class="showToolbar ? 'rounded-b-brand' : 'rounded-brand'"
          :style="{ height: containerHeight }"
        >
          <!-- PDF render — always in DOM; margin:auto centres when zoom <100%, overflows when >100% -->
          <div
            class="py-4 px-4 box-border"
            :style="{
              width: `${localZoom}%`,
              margin: '0 auto',
            }"
          >
            <component
              :is="VuePdfEmbed"
              v-if="VuePdfEmbed"
              :source="pdfSrc"
              :page="currentPage"
              class="border border-b-border"
              @loaded="onLoaded"
              @rendered="onRendered"
              @loading-failed="onLoadError"
            />
          </div>

          <!-- Loading overlay — sits on top until @rendered fires -->
          <div
            v-if="isLoading"
            class="absolute inset-0 flex items-center justify-center gap-2 text-b-muted bg-b-surface2 z-10"
          >
            <AppIcon icon="progress_activity" size="24" class="animate-spin" />
            <span class="text-sm">Loading PDF…</span>
          </div>

          <!-- Error overlay -->
          <div
            v-if="hasError"
            class="absolute inset-0 flex flex-col items-center justify-center gap-2 bg-b-surface2 z-10"
          >
            <AppIcon icon="error" size="36" class="text-st-danger" />
            <span class="text-sm text-b-muted">Failed to load PDF</span>
          </div>
        </div>

        <!-- Caption -->
        <p v-if="caption" class="mt-2.5 text-center text-[13px] text-b-muted">
          {{ caption }}
        </p>
      </template>
    </div>
  </div>
</template>
