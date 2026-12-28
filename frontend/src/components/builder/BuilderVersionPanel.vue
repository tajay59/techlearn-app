<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import api from '@/composables/useApi'
import { allPages } from '@/utils/paging'
import { useBuilderStore } from '@/stores/builder'
import { apiErrorMessage } from '@/utils/apiError'
import { useConfirm } from '@/composables/useConfirm'
import ViewerBlock from '@/components/viewer/ViewerBlock.vue'
import type { AnyBlock, PageTree } from '@/types/tutorial'

const props = defineProps<{ tutorialId: string }>()
const emit = defineEmits<{
  close: []
  restored: []
}>()

const builder = useBuilderStore()
const confirm = useConfirm()

interface Version {
  id: string
  version_number: number
  type: 'autosave' | 'manual' | 'published'
  label: string | null
  diff_summary: string | null
  created_at: string
  created_by: string
}

interface DiffChange {
  op: 'add' | 'remove' | 'modify'
  block_id: string
  type: string
  summary: string
}

interface DiffResult {
  from_version: {
    id: string
    version_number: number
    type: string
    label: string | null
    created_at: string
  }
  to_version: {
    id: string
    version_number: number
    type: string
    label: string | null
    created_at: string
  }
  changes: DiffChange[]
  stats: { added: number; removed: number; modified: number }
}

// ── State ──────────────────────────────────────────────────────────────────────
const versions = ref<Version[]>([])
const loading = ref(true)
const restoring = ref<string | null>(null)
const previewing = ref<{ version: Version; tree: PageTree } | null>(null)
const previewLoading = ref(false)
const toast = ref<{ msg: string; type: 'ok' | 'err' } | null>(null)

// Compare mode
const compareMode = ref(false)
const compareA = ref<string | null>(null) // older version id
const compareB = ref<string | null>(null) // newer version id
const diffResult = ref<DiffResult | null>(null)
const diffLoading = ref(false)

const canCompare = computed(
  () => compareA.value && compareB.value && compareA.value !== compareB.value,
)

// ── Helpers ────────────────────────────────────────────────────────────────────
function showToast(msg: string, type: 'ok' | 'err', shownMs = 3000) {
  toast.value = { msg, type }
  setTimeout(() => {
    toast.value = null
  }, shownMs)
}

const TYPE_STYLE: Record<string, string> = {
  autosave: 'bg-gray-100 text-gray-500',
  manual: 'bg-blue-100 text-blue-700',
  published: 'bg-green-100 text-green-700',
}

const OP_STYLE: Record<string, string> = {
  add: 'bg-green-50 border-green-200 text-green-700',
  remove: 'bg-red-50 border-red-200 text-red-700',
  modify: 'bg-amber-50 border-amber-200 text-amber-700',
}

const OP_ICON: Record<string, string> = {
  add: 'add_circle',
  remove: 'remove_circle',
  modify: 'edit',
}

function fmtDate(iso: string) {
  const d = new Date(iso)
  const diff = Date.now() - d.getTime()
  const mins = Math.floor(diff / 60000)
  const hours = Math.floor(diff / 3600000)
  const days = Math.floor(diff / 86400000)
  if (mins < 2) return 'just now'
  if (mins < 60) return `${mins}m ago`
  if (hours < 24) return `${hours}h ago`
  if (days < 7) return `${days}d ago`
  return d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short' })
}

// ── Data fetching ──────────────────────────────────────────────────────────────
onMounted(fetchVersions)

async function fetchVersions() {
  loading.value = true
  try {
    versions.value = await allPages<Version>(`/tutorials/${props.tutorialId}/versions`, {}, 500)
  } catch {
    showToast('Could not load versions', 'err')
  } finally {
    loading.value = false
  }
}

async function openPreview(v: Version) {
  previewLoading.value = true
  previewing.value = null
  try {
    const res = await api.get(`/tutorials/${props.tutorialId}/versions/${v.id}`)
    previewing.value = { version: v, tree: res.data.page_tree as PageTree }
  } catch {
    showToast('Could not load snapshot', 'err')
  } finally {
    previewLoading.value = false
  }
}

async function restore(v: Version) {
  const name = `v${v.version_number}`
  if (builder.isDirty) {
    const yes = await confirm({
      title: `Restore ${name}?`,
      message:
        'You have changes that aren’t saved. They are saved as a version first, so that you can go back to them.',
      accept: 'Save and restore',
    })
    if (!yes) return
  }
  restoring.value = v.id
  try {
    if (builder.isDirty) await builder.saveManual(`Before restoring ${name}`)
    await api.post(`/tutorials/${props.tutorialId}/versions/${v.id}/restore`)
    try {
      await builder.loadTutorial(props.tutorialId)
    } catch {
      showToast(`Restored to ${name}, but it couldn’t be loaded. Reload the page.`, 'err', 15000)
      return
    }
    await fetchVersions()
    previewing.value = null
    showToast(`Restored to ${name}`, 'ok')
    emit('restored')
  } catch (err) {
    // An old version can hold a setting that is refused today; the answer names it.
    const reason = apiErrorMessage(err)
    if (reason) showToast(`Not restored: ${reason}`, 'err', 8000)
    else showToast('Restore failed', 'err')
  } finally {
    restoring.value = null
  }
}

// ── Compare ────────────────────────────────────────────────────────────────────
function toggleCompareMode() {
  compareMode.value = !compareMode.value
  if (!compareMode.value) {
    compareA.value = null
    compareB.value = null
    diffResult.value = null
  }
}

function toggleCompareSelect(id: string) {
  if (compareA.value === id) {
    compareA.value = null
    return
  }
  if (compareB.value === id) {
    compareB.value = null
    return
  }
  if (!compareA.value) {
    compareA.value = id
    return
  }
  if (!compareB.value) {
    compareB.value = id
    return
  }
  // Both already selected — replace the older pick
  compareA.value = id
}

function compareLabel(id: string): 'A' | 'B' | null {
  if (compareA.value === id) return 'A'
  if (compareB.value === id) return 'B'
  return null
}

async function runCompare() {
  if (!canCompare.value) return
  diffLoading.value = true
  diffResult.value = null
  try {
    // Sort so v1 is older by version_number
    const vA = versions.value.find(v => v.id === compareA.value)!
    const vB = versions.value.find(v => v.id === compareB.value)!
    const [older, newer] = vA.version_number < vB.version_number ? [vA, vB] : [vB, vA]
    const res = await api.get(`/tutorials/${props.tutorialId}/versions/compare`, {
      params: { v1: older.id, v2: newer.id },
    })
    diffResult.value = res.data as DiffResult
  } catch {
    showToast('Compare failed', 'err')
  } finally {
    diffLoading.value = false
  }
}
</script>

<template>
  <!-- ── Panel ──────────────────────────────────────────────────────────────── -->
  <aside class="w-72 shrink-0 bg-white border-l border-gray-200 flex flex-col overflow-hidden">
    <!-- Header -->
    <div class="h-12 flex items-center px-4 border-b border-gray-100 shrink-0 gap-1.5">
      <AppIcon icon="history" class="text-[18px] text-gray-500" />
      <span class="text-sm font-semibold text-gray-900">Version History</span>

      <!-- Compare toggle -->
      <button
        class="ml-auto flex items-center gap-1 px-2 py-1 rounded-lg text-xs font-medium transition-colors"
        :class="
          compareMode
            ? 'bg-violet-100 text-violet-700'
            : 'text-gray-400 hover:bg-gray-100 hover:text-gray-700'
        "
        @click="toggleCompareMode"
        title="Compare two versions"
      >
        <AppIcon icon="difference" class="text-[14px]" />
        Compare
      </button>

      <button
        class="w-7 h-7 rounded-lg flex items-center justify-center text-gray-400 hover:bg-gray-100 hover:text-gray-700 transition-colors"
        @click="emit('close')"
      >
        <AppIcon icon="close" class="text-[18px]" />
      </button>
    </div>

    <!-- Compare instruction banner -->
    <Transition name="fade">
      <div
        v-if="compareMode && !diffResult"
        class="mx-3 mt-3 px-3 py-2 rounded-lg bg-violet-50 border border-violet-200 text-xs text-violet-700 space-y-1"
      >
        <p class="font-medium">Select two versions to compare</p>
        <p class="text-violet-500">
          {{
            compareA && compareB
              ? 'Ready — click Compare'
              : compareA
                ? '1 selected — pick another'
                : 'Click any version to mark A'
          }}
        </p>
      </div>
    </Transition>

    <!-- Toast -->
    <Transition name="fade">
      <div
        v-if="toast"
        class="mx-3 mt-3 flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-medium"
        :class="toast.type === 'ok' ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'"
      >
        <AppIcon :icon="toast.type === 'ok' ? 'check_circle' : 'error'" class="text-[14px]" />
        {{ toast.msg }}
      </div>
    </Transition>

    <!-- Loading skeleton -->
    <div v-if="loading" class="flex-1 p-3 space-y-2">
      <div
        v-for="n in 5"
        :key="n"
        class="rounded-xl border border-gray-100 p-3 space-y-2 animate-pulse"
      >
        <div class="h-3 bg-gray-200 rounded w-3/4" />
        <div class="h-2 bg-gray-100 rounded w-1/2" />
        <div class="flex gap-2 pt-1">
          <div class="h-6 bg-gray-100 rounded-lg w-16" />
          <div class="h-6 bg-gray-100 rounded-lg w-16" />
        </div>
      </div>
    </div>

    <!-- Empty state -->
    <div
      v-else-if="versions.length === 0"
      class="flex-1 flex flex-col items-center justify-center p-6 text-center"
    >
      <AppIcon icon="history" class="text-4xl text-gray-200 block mb-3" />
      <p class="text-sm text-gray-400">No versions yet</p>
      <p class="text-xs text-gray-300 mt-1">Save a manual snapshot to start tracking history.</p>
    </div>

    <!-- Version list -->
    <div v-else class="flex-1 overflow-y-auto p-3 space-y-2">
      <div
        v-for="v in versions"
        :key="v.id"
        class="rounded-xl border p-3 transition-colors relative"
        :class="[
          v.type === 'published' ? 'border-green-200 bg-green-50/50' : 'border-gray-100 bg-white',
          compareMode && (compareA === v.id || compareB === v.id) ? 'ring-2 ring-violet-400' : '',
          compareMode ? 'cursor-pointer hover:border-violet-300' : 'hover:border-gray-200',
        ]"
        @click="compareMode ? toggleCompareSelect(v.id) : undefined"
      >
        <!-- Compare label badge (A/B) -->
        <span
          v-if="compareMode && compareLabel(v.id)"
          class="absolute top-2 right-2 w-5 h-5 rounded-full bg-violet-600 text-white text-[10px] font-bold flex items-center justify-center"
          >{{ compareLabel(v.id) }}</span
        >

        <!-- Version header row -->
        <div class="flex items-center gap-2 mb-1">
          <span class="text-xs font-semibold text-gray-900">v{{ v.version_number }}</span>
          <span
            class="text-[10px] font-medium px-1.5 py-0.5 rounded-full"
            :class="TYPE_STYLE[v.type] ?? 'bg-gray-100 text-gray-500'"
            >{{ v.type }}</span
          >
          <AppIcon icon="public" class="text-[14px] text-green-500" v-if="v.type === 'published'" />
          <span class="ml-auto text-[10px] text-gray-400">{{ fmtDate(v.created_at) }}</span>
        </div>

        <!-- Label / diff summary -->
        <p v-if="v.label" class="text-xs text-gray-600 mb-1 truncate" :title="v.label">
          {{ v.label }}
        </p>
        <p
          v-else-if="v.diff_summary"
          class="text-xs text-gray-400 mb-1 truncate"
          :title="v.diff_summary"
        >
          {{ v.diff_summary }}
        </p>

        <!-- Actions (hidden in compare mode) -->
        <div v-if="!compareMode" class="flex items-center gap-1.5 mt-2">
          <button
            :disabled="previewLoading"
            class="flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs font-medium border transition-colors"
            :class="
              previewLoading
                ? 'border-gray-100 text-gray-300 cursor-not-allowed'
                : 'border-gray-200 text-gray-600 hover:bg-gray-50'
            "
            @click.stop="openPreview(v)"
          >
            <AppIcon icon="visibility" class="text-[13px]" />
            Preview
          </button>
          <button
            :disabled="restoring !== null"
            class="flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs font-medium transition-colors"
            :class="
              restoring === v.id
                ? 'bg-blue-100 text-blue-400 cursor-not-allowed'
                : restoring !== null
                  ? 'bg-gray-100 text-gray-300 cursor-not-allowed'
                  : 'bg-blue-50 text-blue-600 hover:bg-blue-100'
            "
            @click.stop="restore(v)"
          >
            <AppIcon
              :icon="restoring === v.id ? 'progress_activity' : 'restore'"
              class="text-[13px]"
              :class="restoring === v.id ? 'animate-spin' : ''"
            />
            {{ restoring === v.id ? 'Restoring…' : 'Restore' }}
          </button>
        </div>
      </div>
    </div>

    <!-- Footer -->
    <div class="px-3 py-2 border-t border-gray-100 shrink-0">
      <!-- Compare action bar -->
      <div v-if="compareMode" class="flex gap-2">
        <button
          :disabled="!canCompare || diffLoading"
          class="flex-1 flex items-center justify-center gap-1.5 py-1.5 rounded-lg text-xs font-medium transition-colors"
          :class="
            canCompare && !diffLoading
              ? 'bg-violet-600 text-white hover:bg-violet-700'
              : 'bg-gray-100 text-gray-300 cursor-not-allowed'
          "
          @click="runCompare"
        >
          <AppIcon
            :icon="diffLoading ? 'progress_activity' : 'difference'"
            class="text-[14px]"
            :class="diffLoading ? 'animate-spin' : ''"
          />
          {{ diffLoading ? 'Comparing…' : 'Compare' }}
        </button>
        <button
          v-if="diffResult"
          class="px-3 py-1.5 rounded-lg text-xs text-gray-500 hover:bg-gray-100 transition-colors border border-gray-200"
          @click="
            () => {
              diffResult = null
              compareA = null
              compareB = null
            }
          "
        >
          Clear
        </button>
      </div>

      <!-- Normal refresh -->
      <button
        v-else
        :disabled="loading"
        class="w-full flex items-center justify-center gap-1.5 py-1.5 rounded-lg text-xs text-gray-400 hover:text-gray-700 hover:bg-gray-50 transition-colors"
        @click="fetchVersions"
      >
        <AppIcon icon="refresh" class="text-[14px]" />
        Refresh
      </button>
    </div>
  </aside>

  <!-- ── Diff result modal ────────────────────────────────────────────────────── -->
  <Transition name="modal">
    <div v-if="diffResult" class="fixed inset-0 z-40 flex">
      <div class="absolute inset-0 bg-black/50" @click="diffResult = null" />
      <div class="relative z-10 ml-auto w-full max-w-lg bg-white flex flex-col shadow-2xl">
        <!-- Header -->
        <div class="h-14 flex items-center px-6 border-b border-gray-200 shrink-0 gap-3">
          <AppIcon icon="difference" class="text-[20px] text-violet-600" />
          <div class="flex-1 min-w-0">
            <p class="text-sm font-semibold text-gray-900">
              v{{ diffResult.from_version.version_number }} → v{{
                diffResult.to_version.version_number
              }}
            </p>
            <p class="text-xs text-gray-400 truncate">
              {{ fmtDate(diffResult.from_version.created_at) }} →
              {{ fmtDate(diffResult.to_version.created_at) }}
            </p>
          </div>
          <button
            class="w-8 h-8 rounded-lg flex items-center justify-center text-gray-400 hover:bg-gray-100 transition-colors"
            @click="diffResult = null"
          >
            <AppIcon icon="close" class="text-[18px]" />
          </button>
        </div>

        <!-- Stats bar -->
        <div class="flex border-b border-gray-100 shrink-0">
          <div class="flex-1 flex flex-col items-center py-3 border-r border-gray-100">
            <span class="text-lg font-bold text-green-600">+{{ diffResult.stats.added }}</span>
            <span class="text-xs text-gray-400">Added</span>
          </div>
          <div class="flex-1 flex flex-col items-center py-3 border-r border-gray-100">
            <span class="text-lg font-bold text-red-500">-{{ diffResult.stats.removed }}</span>
            <span class="text-xs text-gray-400">Removed</span>
          </div>
          <div class="flex-1 flex flex-col items-center py-3">
            <span class="text-lg font-bold text-amber-500">~{{ diffResult.stats.modified }}</span>
            <span class="text-xs text-gray-400">Modified</span>
          </div>
        </div>

        <!-- Changes list -->
        <div class="flex-1 overflow-y-auto p-4 space-y-2">
          <div
            v-if="diffResult.changes.length === 0"
            class="flex flex-col items-center justify-center py-16 text-center"
          >
            <AppIcon icon="check_circle" class="text-4xl text-gray-200 block mb-3" />
            <p class="text-sm text-gray-400">No differences found</p>
            <p class="text-xs text-gray-300 mt-1">These two versions have identical content.</p>
          </div>
          <div
            v-for="change in diffResult.changes"
            :key="change.block_id"
            class="flex items-start gap-3 px-3 py-2.5 rounded-lg border text-xs"
            :class="OP_STYLE[change.op]"
          >
            <AppIcon :icon="OP_ICON[change.op]" class="text-[16px] mt-0.5 shrink-0" />
            <div class="flex-1 min-w-0">
              <div class="flex items-center gap-2">
                <span class="font-semibold capitalize">{{ change.op }}</span>
                <span class="font-mono text-[10px] opacity-60">{{ change.type }}</span>
              </div>
              <p class="opacity-70 mt-0.5 truncate" :title="change.summary">{{ change.summary }}</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  </Transition>

  <!-- ── Preview modal ───────────────────────────────────────────────────────── -->
  <Transition name="modal">
    <div v-if="previewing || previewLoading" class="fixed inset-0 z-40 flex">
      <div class="absolute inset-0 bg-black/50" @click="previewing = null" />
      <div class="relative z-10 ml-auto w-full max-w-2xl bg-white flex flex-col shadow-2xl">
        <!-- Modal header -->
        <div class="h-14 flex items-center px-6 border-b border-gray-200 shrink-0">
          <div v-if="previewing" class="flex items-center gap-2">
            <span class="font-semibold text-gray-900 text-sm"
              >Snapshot — v{{ previewing.version.version_number }}</span
            >
            <span
              class="text-xs px-2 py-0.5 rounded-full font-medium"
              :class="TYPE_STYLE[previewing.version.type]"
              >{{ previewing.version.type }}</span
            >
            <span class="text-xs text-gray-400">{{ fmtDate(previewing.version.created_at) }}</span>
          </div>
          <div v-else class="flex items-center gap-2 text-gray-400">
            <AppIcon icon="progress_activity" class="text-[16px] animate-spin" />
            <span class="text-sm">Loading snapshot…</span>
          </div>
          <button
            class="ml-auto w-8 h-8 rounded-lg flex items-center justify-center text-gray-400 hover:bg-gray-100 transition-colors"
            @click="previewing = null"
          >
            <AppIcon icon="close" class="text-[18px]" />
          </button>
        </div>

        <!-- Read-only content -->
        <div class="flex-1 overflow-y-auto px-8 py-8 bg-gray-50">
          <div v-if="previewing" class="page-content space-y-6">
            <div
              v-for="block in (previewing.tree.layout ?? [])
                .filter((b: AnyBlock) => b.visible)
                .sort((a: AnyBlock, b: AnyBlock) => a.display_order - b.display_order)"
              :key="block.id"
            >
              <ViewerBlock :block="block" tutorial-id="preview" />
            </div>
            <div
              v-if="!previewing.tree.layout?.length"
              class="text-center py-16 text-gray-400 text-sm"
            >
              This snapshot has no blocks.
            </div>
          </div>
        </div>

        <!-- Modal footer -->
        <div
          v-if="previewing"
          class="px-6 py-4 border-t border-gray-200 flex items-center justify-between shrink-0 bg-white"
        >
          <p class="text-xs text-gray-400">
            {{ (previewing.tree.layout ?? []).length }} block{{
              (previewing.tree.layout ?? []).length === 1 ? '' : 's'
            }}
          </p>
          <button
            :disabled="restoring === previewing.version.id"
            class="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium text-white transition-colors"
            :class="
              restoring === previewing.version.id
                ? 'bg-blue-300 cursor-not-allowed'
                : 'bg-blue-600 hover:bg-blue-700'
            "
            @click="restore(previewing.version)"
          >
            <AppIcon
              :icon="restoring === previewing.version.id ? 'progress_activity' : 'restore'"
              class="text-[16px]"
              :class="restoring === previewing.version.id ? 'animate-spin' : ''"
            />
            {{ restoring === previewing.version.id ? 'Restoring…' : 'Restore this version' }}
          </button>
        </div>
      </div>
    </div>
  </Transition>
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
