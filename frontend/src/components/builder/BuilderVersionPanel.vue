<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import api from '@/composables/useApi'
import { allPages } from '@/utils/paging'
import { useBuilderStore } from '@/stores/builder'
import { apiErrorMessage } from '@/utils/apiError'
import { useConfirm } from '@/composables/useConfirm'
import { useFocusReturn } from '@/composables/useFocusReturn'
import { useToast } from '@/composables/useToast'
import StatusChip from '@/components/shared/StatusChip.vue'
import ViewerBlock from '@/components/viewer/ViewerBlock.vue'
import type { AnyBlock, PageTree } from '@/types/tutorial'

const props = defineProps<{ tutorialId: string }>()
const emit = defineEmits<{
  close: []
  restored: []
}>()

const builder = useBuilderStore()
const pageToast = useToast() // for messages that outlive this panel
const confirm = useConfirm()

interface Version {
  id: string
  version_number: number
  type: 'autosave' | 'manual' | 'published'
  label: string | null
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
const failed = ref(false) // an answer that never came isn't an empty history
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

const diffOpen = computed({
  get: () => diffResult.value !== null,
  set: open => {
    if (!open) diffResult.value = null
  },
})
const previewOpen = computed({
  get: () => previewing.value !== null || previewLoading.value,
  set: open => {
    if (!open) previewing.value = null
  },
})
useFocusReturn(diffOpen)
useFocusReturn(previewOpen)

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

const OP_STYLE: Record<string, string> = {
  add: 'bg-st-success-tint text-st-success',
  remove: 'bg-st-danger-tint text-st-danger',
  modify: 'bg-st-warning-tint text-st-warning',
}

const STATS = [
  { key: 'added', label: 'Added', sign: '+', look: 'text-st-success' },
  { key: 'removed', label: 'Removed', sign: '-', look: 'text-st-danger' },
  { key: 'modified', label: 'Modified', sign: '~', look: 'text-st-warning' },
] as const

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
  failed.value = false
  try {
    versions.value = await allPages<Version>(`/tutorials/${props.tutorialId}/versions`, {}, 500)
  } catch {
    failed.value = true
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
    pageToast.add({ severity: 'success', summary: `Restored to ${name}`, life: 5000 })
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
function clearCompare() {
  compareA.value = null
  compareB.value = null
  diffResult.value = null
}

function toggleCompareMode() {
  compareMode.value = !compareMode.value
  if (!compareMode.value) clearCompare()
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
  <aside class="flex w-72 shrink-0 flex-col overflow-hidden border-l border-b-border bg-b-card">
    <div class="flex h-12 shrink-0 items-center gap-1 border-b border-b-border pl-4 pr-2">
      <h2 class="mr-auto text-[14px] font-semibold text-b-ink">Version History</h2>
      <button
        type="button"
        class="btn btn-sm btn-quiet aria-pressed:bg-b-surface2"
        title="Compare two versions"
        :aria-pressed="compareMode"
        @click="toggleCompareMode"
      >
        Compare
      </button>
      <button
        type="button"
        class="btn-icon"
        title="Close version history"
        aria-label="Close version history"
        @click="emit('close')"
      >
        <AppIcon icon="close" size="18" />
      </button>
    </div>

    <div
      v-if="compareMode && !diffResult"
      class="border-b border-b-border bg-b-surface px-4 py-3 text-[12.5px] leading-5"
      role="status"
    >
      <p class="font-medium text-b-ink">Select two versions to compare</p>
      <p class="text-b-muted">
        {{
          compareA && compareB
            ? 'Ready — click Compare'
            : compareA
              ? '1 selected — pick another'
              : 'Click any version to mark A'
        }}
      </p>
    </div>

    <p
      v-if="toast"
      class="flex items-start gap-2 border-b border-b-border px-4 py-2.5 text-[12.5px] font-medium leading-5"
      :class="
        toast.type === 'ok'
          ? 'bg-st-success-tint text-st-success'
          : 'bg-st-danger-tint text-st-danger'
      "
      :role="toast.type === 'ok' ? 'status' : 'alert'"
    >
      <AppIcon
        :icon="toast.type === 'ok' ? 'check_circle' : 'error'"
        size="16"
        class="mt-0.5 shrink-0"
      />
      {{ toast.msg }}
    </p>

    <div v-if="loading" class="flex-1 divide-y divide-b-border" aria-hidden="true">
      <div v-for="n in 5" :key="n" class="space-y-2.5 px-4 py-3.5">
        <div class="skeleton h-3.5 w-3/4" />
        <div class="skeleton h-3 w-1/2" />
      </div>
    </div>

    <p v-else-if="failed" role="alert" class="flex-1 px-4 py-6 text-[13.5px] text-st-danger">
      Could not load versions
    </p>

    <div v-else-if="versions.length === 0" class="flex-1 px-4 py-6 text-[13.5px] leading-6">
      <p class="font-medium text-b-ink">No versions yet</p>
      <p class="text-b-muted">Save a manual snapshot to start tracking history.</p>
    </div>

    <ol v-else class="flex-1 divide-y divide-b-border overflow-y-auto">
      <li v-for="v in versions" :key="v.id">
        <!-- While comparing, the whole row is the button that picks a version -->
        <component
          :is="compareMode ? 'button' : 'div'"
          v-bind="compareMode ? { type: 'button', 'aria-pressed': !!compareLabel(v.id) } : {}"
          class="block w-full px-4 py-3 text-left"
          :class="[
            compareMode && 'cursor-pointer hover:bg-b-surface',
            compareMode && compareLabel(v.id) && 'bg-brand/8 hover:bg-brand/8',
          ]"
          @click="compareMode ? toggleCompareSelect(v.id) : undefined"
        >
          <span class="flex items-center gap-2">
            <span
              v-if="compareMode && compareLabel(v.id)"
              class="grid size-5 shrink-0 place-items-center rounded-chip bg-brand font-mono text-[12px] font-medium text-brand-on"
              >{{ compareLabel(v.id) }}</span
            >
            <span class="font-mono text-[13px] font-medium text-b-ink"
              >v{{ v.version_number }}</span
            >
            <StatusChip :status="v.type" />
            <span class="ml-auto text-[12px] text-b-muted">{{ fmtDate(v.created_at) }}</span>
          </span>
          <span
            v-if="v.label"
            class="mt-1 block truncate text-[12.5px] text-b-ink2"
            :title="v.label"
            >{{ v.label }}</span
          >
          <span v-if="!compareMode" class="mt-2.5 flex gap-2">
            <button
              type="button"
              class="btn btn-sm"
              :disabled="previewLoading"
              @click.stop="openPreview(v)"
            >
              Preview
            </button>
            <button
              type="button"
              class="btn btn-sm"
              :disabled="restoring !== null"
              :aria-busy="restoring === v.id"
              @click.stop="restore(v)"
            >
              {{ restoring === v.id ? 'Restoring…' : 'Restore' }}
            </button>
          </span>
        </component>
      </li>
    </ol>

    <div class="flex shrink-0 gap-2 border-t border-b-border p-3">
      <template v-if="compareMode">
        <button
          type="button"
          class="btn btn-sm btn-primary flex-1"
          :disabled="!canCompare || diffLoading"
          :aria-busy="diffLoading"
          @click="runCompare"
        >
          {{ diffLoading ? 'Comparing…' : 'Compare' }}
        </button>
        <button v-if="diffResult" type="button" class="btn btn-sm" @click="clearCompare">
          Clear
        </button>
      </template>
      <button
        v-else
        type="button"
        class="btn btn-sm btn-quiet flex-1"
        :disabled="loading"
        @click="fetchVersions"
      >
        <AppIcon icon="refresh" size="16" />Refresh
      </button>
    </div>
  </aside>

  <!-- ── What changed between two versions ─────────────────────────────────── -->
  <VDialog v-model="diffOpen" max-width="600" scrollable aria-labelledby="version-diff-title">
    <VCard v-if="diffResult" class="!text-b-ink">
      <div class="flex items-start gap-3 border-b border-b-border py-4 pl-6 pr-3">
        <div class="min-w-0 flex-1">
          <h2 id="version-diff-title" class="font-mono text-[16px] font-medium leading-6">
            v{{ diffResult.from_version.version_number }} → v{{
              diffResult.to_version.version_number
            }}
          </h2>
          <p class="text-[13px] text-b-muted">
            {{ fmtDate(diffResult.from_version.created_at) }} →
            {{ fmtDate(diffResult.to_version.created_at) }}
          </p>
        </div>
        <button type="button" class="btn-icon" aria-label="Close" @click="diffOpen = false">
          <AppIcon icon="close" size="20" />
        </button>
      </div>
      <dl class="flex gap-8 border-b border-b-border px-6 py-3 text-[13px]">
        <div v-for="s in STATS" :key="s.key" class="flex items-baseline gap-1.5">
          <dt class="order-2 text-b-muted">{{ s.label }}</dt>
          <dd class="font-mono text-[16px] font-medium" :class="s.look">
            {{ s.sign }}{{ diffResult.stats[s.key] }}
          </dd>
        </div>
      </dl>
      <div class="min-h-0 overflow-y-auto px-6 py-2">
        <div v-if="diffResult.changes.length === 0" class="py-8 text-[14px] leading-6">
          <p class="font-medium">No differences found</p>
          <p class="text-b-muted">These two versions have identical content.</p>
        </div>
        <ul class="divide-y divide-b-border">
          <li
            v-for="change in diffResult.changes"
            :key="change.block_id"
            class="flex items-start gap-3 py-3 text-[13px] leading-5"
          >
            <span
              class="inline-flex h-[22px] w-16 shrink-0 items-center justify-center rounded-chip font-mono text-[12px] font-medium"
              :class="OP_STYLE[change.op]"
              >{{ change.op }}</span
            >
            <span class="min-w-0">
              <span class="font-mono text-[12.5px] text-b-ink2">{{ change.type }}</span>
              <span class="block break-words text-b-ink">{{ change.summary }}</span>
            </span>
          </li>
        </ul>
      </div>
    </VCard>
  </VDialog>

  <!-- ── One version as readers would see it ───────────────────────────────── -->
  <VDialog v-model="previewOpen" max-width="860" scrollable aria-labelledby="version-preview-title">
    <VCard class="!text-b-ink">
      <div class="flex min-h-14 items-center gap-2.5 border-b border-b-border pl-6 pr-3">
        <template v-if="previewing">
          <h2 id="version-preview-title" class="display text-[17px] font-semibold">
            Snapshot — v{{ previewing.version.version_number }}
          </h2>
          <StatusChip :status="previewing.version.type" />
          <span class="text-[13px] text-b-muted">{{ fmtDate(previewing.version.created_at) }}</span>
        </template>
        <h2 v-else id="version-preview-title" class="text-[14px] text-b-muted" role="status">
          Loading snapshot…
        </h2>
        <button
          type="button"
          class="btn-icon ml-auto"
          aria-label="Close"
          @click="previewing = null"
        >
          <AppIcon icon="close" size="20" />
        </button>
      </div>
      <div class="min-h-40 overflow-y-auto bg-b-surface px-4 py-6 sm:px-8" tabindex="0">
        <div v-if="previewing" class="page-content space-y-6">
          <div
            v-for="block in (previewing.tree.layout ?? [])
              .filter((b: AnyBlock) => b.visible)
              .sort((a: AnyBlock, b: AnyBlock) => a.display_order - b.display_order)"
            :key="block.id"
          >
            <ViewerBlock :block="block" tutorial-id="preview" />
          </div>
          <p v-if="!previewing.tree.layout?.length" class="py-8 text-[14px] text-b-muted">
            This snapshot has no blocks.
          </p>
        </div>
      </div>
      <div
        v-if="previewing"
        class="flex items-center justify-between gap-4 border-t border-b-border px-6 py-4"
      >
        <p class="text-[13px] text-b-muted">
          {{ (previewing.tree.layout ?? []).length }} block{{
            (previewing.tree.layout ?? []).length === 1 ? '' : 's'
          }}
        </p>
        <button
          type="button"
          class="btn btn-primary"
          :disabled="restoring === previewing.version.id"
          :aria-busy="restoring === previewing.version.id"
          @click="restore(previewing.version)"
        >
          {{ restoring === previewing.version.id ? 'Restoring…' : 'Restore this version' }}
        </button>
      </div>
    </VCard>
  </VDialog>
</template>
