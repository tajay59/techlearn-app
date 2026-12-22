<script setup lang="ts">
import { ref, shallowRef, computed, watch } from 'vue'
import { safeFile } from '@/utils/safeUrl'

const props = defineProps<{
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
}>()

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
        class="flex flex-col items-center justify-center gap-2 bg-gray-50 rounded-xl py-12"
      >
        <AppIcon icon="picture_as_pdf" size="48" class="text-red-300" />
        <span class="text-xs text-gray-600">No PDF selected</span>
      </div>

      <template v-else>
        <!-- Toolbar -->
        <div
          v-if="showToolbar !== false"
          class="flex items-center gap-1 px-2 py-1.5 bg-gray-50 border border-gray-200 rounded-xl mb-2"
        >
          <!-- Page navigation -->
          <button
            class="w-7 h-7 flex items-center justify-center rounded-lg text-gray-600 hover:bg-gray-200 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
            :disabled="currentPage <= 1 || isLoading"
            @click="prevPage"
          >
            <AppIcon icon="chevron_left" size="18" />
          </button>
          <span class="text-xs text-gray-600 min-w-16 text-center select-none">
            {{ isLoading ? '…' : `${currentPage} / ${pageCount || '?'}` }}
          </span>
          <button
            class="w-7 h-7 flex items-center justify-center rounded-lg text-gray-600 hover:bg-gray-200 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
            :disabled="!pageCount || currentPage >= pageCount || isLoading"
            @click="nextPage"
          >
            <AppIcon icon="chevron_right" size="18" />
          </button>

          <div class="w-px h-5 bg-gray-200 mx-1" />

          <!-- Zoom -->
          <button
            class="w-7 h-7 flex items-center justify-center rounded-lg text-gray-600 hover:bg-gray-200 disabled:opacity-30 transition-colors"
            :disabled="localZoom <= 25"
            @click="zoomOut"
          >
            <AppIcon icon="remove" size="18" />
          </button>
          <span class="text-xs text-gray-600 min-w-10 text-center select-none"
            >{{ localZoom }}%</span
          >
          <button
            class="w-7 h-7 flex items-center justify-center rounded-lg text-gray-600 hover:bg-gray-200 disabled:opacity-30 transition-colors"
            :disabled="localZoom >= 400"
            @click="zoomIn"
          >
            <AppIcon icon="add" size="18" />
          </button>

          <!-- Download -->
          <a
            v-if="allowDownload && downloadUrl"
            :href="downloadUrl"
            download
            class="ml-auto w-7 h-7 flex items-center justify-center rounded-lg text-gray-500 hover:bg-gray-200 hover:text-gray-700 transition-colors"
            title="Download PDF"
          >
            <AppIcon icon="download" size="18" />
          </a>
        </div>

        <!-- PDF content area -->
        <div
          class="relative overflow-auto rounded-xl border border-gray-200 bg-gray-100"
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
              class="shadow-md"
              @loaded="onLoaded"
              @rendered="onRendered"
              @loading-failed="onLoadError"
            />
          </div>

          <!-- Loading overlay — sits on top until @rendered fires -->
          <div
            v-if="isLoading"
            class="absolute inset-0 flex items-center justify-center gap-2 text-gray-600 bg-gray-100 z-10"
          >
            <AppIcon icon="progress_activity" size="24" class="animate-spin" />
            <span class="text-sm">Loading PDF…</span>
          </div>

          <!-- Error overlay -->
          <div
            v-if="hasError"
            class="absolute inset-0 flex flex-col items-center justify-center gap-2 bg-gray-100 z-10"
          >
            <AppIcon icon="error" size="36" class="text-red-400" />
            <span class="text-sm text-gray-500">Failed to load PDF</span>
          </div>
        </div>

        <!-- Caption -->
        <p v-if="caption" class="text-xs text-gray-500 italic mt-2 text-center px-1">
          {{ caption }}
        </p>
      </template>
    </div>
  </div>
</template>
