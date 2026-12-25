<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["author", "editor", "admin"] } }
</route>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useToast } from '@/composables/useToast'
import { useFontPairingStore } from '@/stores/fontPairing'
import { droppedFont, fontName, loadAllFonts } from '@/utils/tutorialFonts'
import { useBuilderStore } from '@/stores/builder'
import { useBuilderUIStore } from '@/stores/builderUI'
import { useTutorialStore } from '@/stores/tutorial'
import { useAuthStore } from '@/stores/auth'
import { apiErrorMessage, problemKind } from '@/utils/apiError'
import { objectId } from '@/utils/objectId'
import BuilderPalette from '@/components/builder/BuilderPalette.vue'
import BuilderBlock from '@/components/builder/BuilderBlock.vue'
import BuilderVersionPanel from '@/components/builder/BuilderVersionPanel.vue'
import BuilderRecoveryModal from '@/components/builder/BuilderRecoveryModal.vue'
import FontPairingExplorer from '@/components/builder/FontPairingExplorer.vue'
import AssetPickerDialog from '@/components/shared/AssetPickerDialog.vue'
import BlockDrawer from '@/components/builder/BlockDrawer.vue'
import TutorialDetailsPanel from '@/components/builder/TutorialDetailsPanel.vue'

import { storeToRefs } from 'pinia'

const route = useRoute('/builder/[[tutorialId]]')
const router = useRouter()
const toast = useToast()
const builder = useBuilderStore()
const ui = useBuilderUIStore()
const tutorialStore = useTutorialStore()
const auth = useAuthStore()

const isNew = computed(() => route.path === '/builder/new')
// The ID in the address, as typed or linked.
const addressId = computed(() => route.params.tutorialId as string | undefined)
// The tutorial to open: only an ObjectId goes into a request address, so an
// address like /builder/..%2F<id>%2Fapprove sends nothing (Security model TH-65).
const tutorialId = computed(() => objectId(addressId.value))

const { componentDrawer } = storeToRefs(ui)

const themeFonts = computed(() => {
  const theme = tutorialStore.current?.theme
  const name = (s?: string | null) => (s ? fontName(s) : null)
  return {
    heading: name(theme?.heading_font),
    body: name(theme?.body_font),
    dropped: [theme?.heading_font, theme?.body_font].some(f => droppedFont(f)),
  }
})

// ── UI state ────────────────────────────────────────────────────────────────
const loading = ref(true)
const locked = ref(false)
// While the tutorial opens, or someone else holds it, the builder underneath
// takes no input: a block added before the page tree arrives was wiped when
// it did, and one added under the locked notice went into this browser's copy.
const blocked = computed(() => loading.value || locked.value)
// The store refuses edits too, for menus that Vuetify moved out of the page.
watch(blocked, value => builder.setInputBlocked(value), { immediate: true })
const showVersions = ref(false)
const showAssetLibrary = ref(false)
const showFontExplorer = ref(false)
const showDetails = ref(false)
const showNewTutorialDialog = ref(false)
const newTitle = ref('')
const newDesc = ref('')
const creating = ref(false)

// ── Drag-and-drop state ──────────────────────────────────────────────────────
const dragIndex = ref<number | null>(null)
const dragOverIndex = ref<number | null>(null)

function onDragStart(index: number) {
  dragIndex.value = index
}

function onDragOver(e: DragEvent, index: number) {
  e.preventDefault()
  dragOverIndex.value = index
}

function onDrop(e: DragEvent, targetIndex: number) {
  e.preventDefault()
  if (dragIndex.value === null || dragIndex.value === targetIndex) {
    dragIndex.value = null
    dragOverIndex.value = null
    return
  }
  builder.moveBlock(dragIndex.value, targetIndex)
  dragIndex.value = null
  dragOverIndex.value = null
}

function onDragEnd() {
  dragIndex.value = null
  dragOverIndex.value = null
}

const updateDrawerState = (mode: 'edit' | 'preview' | 'mobile') => {
  ui.previewMode = mode

  if (mode == 'edit') componentDrawer.value = true
  else componentDrawer.value = false
}

// ── Keyboard shortcuts ───────────────────────────────────────────────────────
function onKeydown(e: KeyboardEvent) {
  if (blocked.value) return
  const tag = (e.target as HTMLElement).tagName
  if (tag === 'INPUT' || tag === 'TEXTAREA' || (e.target as HTMLElement).isContentEditable) return
  if (!e.ctrlKey && !e.metaKey) return
  if (e.key === 'z' || e.key === 'Z') {
    e.preventDefault()
    if (e.shiftKey) builder.redo()
    else builder.undo()
  } else if (e.key === 'y' || e.key === 'Y') {
    e.preventDefault()
    builder.redo()
  }
}

// ── Lifecycle ────────────────────────────────────────────────────────────────
// Each opening of a tutorial gets a number. An opening that a newer one has
// replaced (the address changed again while it loaded) or that outlives the
// page stops at its next step, so it can't put one tutorial's blocks or lock
// under another's address.
let opening = 0

onMounted(async () => {
  loadAllFonts()
  useFontPairingStore().fetchPairs()
  window.addEventListener('keydown', onKeydown)
  if (isNew.value || !addressId.value) {
    showNewTutorialDialog.value = true
    loading.value = false
    return
  }
  if (!tutorialId.value) return noSuchTutorial()
  await init(tutorialId.value)
})

function noSuchTutorial() {
  loading.value = false
  toast.add({
    severity: 'error',
    summary: 'Error',
    detail: 'There is no such tutorial.',
    life: 4000,
  })
  router.push('/dashboard')
}

// Vue reuses this page when only the tutorial in the address changes: after
// "New tutorial" creates one, or a link from one tutorial's builder to
// another's. onMounted doesn't run again, so without this the builder kept
// the previous tutorial (or none) and Save didn't save the new one (roadmap
// P1-2, APD FLOW-3). Let a save in progress finish, release the old lock,
// then open the new tutorial with the panels closed.
watch(addressId, async (raw, old) => {
  if (raw === old) return
  const run = ++opening
  loading.value = true
  showVersions.value = false
  showAssetLibrary.value = false
  showFontExplorer.value = false
  showDetails.value = false
  await savesFinished()
  if (old && old !== 'new' && !locked.value) {
    await builder.releaseLock()
  }
  if (run !== opening) return
  builder.reset()
  locked.value = false
  if (isNew.value || !raw) {
    newTitle.value = ''
    newDesc.value = ''
    showNewTutorialDialog.value = true
    loading.value = false
    return
  }
  showNewTutorialDialog.value = false
  const id = tutorialId.value
  if (!id) return noSuchTutorial()
  await init(id)
})

function savesFinished(): Promise<void> {
  if (!builder.isSaving) return Promise.resolve()
  return new Promise(resolve => {
    const stop = watch(
      () => builder.isSaving,
      saving => {
        if (!saving) {
          stop()
          resolve()
        }
      },
    )
  })
}

onBeforeUnmount(async () => {
  opening++
  // Before the await: a builder opened next sets its own.
  builder.setInputBlocked(false)
  window.removeEventListener('keydown', onKeydown)
  window.removeEventListener('pagehide', releaseLockOnLeaving)
  if (!locked.value && !isNew.value) {
    await builder.releaseLock()
  }
  builder.reset()
})

// Closing the tab releases the lock. sendBeacon can't send the DELETE or the
// Authorization header the route needs; a keepalive fetch can, and the browser
// finishes it after the page is gone (TAD RISK-25). On pagehide, because Safari
// doesn't send beforeunload when a tab is closed.
function releaseLockOnLeaving() {
  if (locked.value || isNew.value || !builder.tutorialId || !auth.accessToken) return
  void fetch(`/api/v1/tutorials/${builder.tutorialId}/lock/release`, {
    method: 'DELETE',
    keepalive: true,
    headers: { Authorization: `Bearer ${auth.accessToken}` },
  }).catch(() => {
    /* the lock expires on its own */
  })
}
window.addEventListener('pagehide', releaseLockOnLeaving)

async function finishInit(run = opening) {
  if (run !== opening) return
  try {
    const acquired = await builder.acquireLock()
    if (run !== opening) return
    locked.value = !acquired
  } catch {
    if (run !== opening) return
    toast.add({ severity: 'error', summary: 'Error', detail: 'Could not open builder', life: 4000 })
    router.push('/dashboard')
  } finally {
    if (run === opening) loading.value = false
  }
}

// When recovery modal resolves (user picks Resume or Discard), finish init.
// builder.reset() also clears it when the address changes to another
// tutorial; no tutorial is loaded then, and the tutorialId watcher opens the
// next one itself.
watch(
  () => builder.pendingRecovery,
  (val, prev) => {
    if (prev !== null && val === null && builder.tutorialId) finishInit()
  },
)

async function init(id: string) {
  const run = ++opening
  loading.value = true
  try {
    await tutorialStore.fetchOne(id)
    if (run !== opening) return
    await builder.loadTutorial(id)
    if (run !== opening) return
    if (builder.pendingRecovery !== null) return // wait for recovery modal
    await finishInit(run)
  } catch (err: any) {
    if (run !== opening) return
    // While an editor or admin has the lock, the author isn't given the page
    // either, so the answer that says who has it comes before the lock is tried.
    if (problemKind(err) === 'tutorial-locked') {
      builder.lockInfo = err.response.data ?? null
      locked.value = true
      loading.value = false
      return
    }
    toast.add({ severity: 'error', summary: 'Error', detail: 'Could not open builder', life: 4000 })
    router.push('/dashboard')
  }
}

// ── Actions ──────────────────────────────────────────────────────────────────
async function createTutorial() {
  if (!newTitle.value.trim() || creating.value) return // Enter pressed twice
  creating.value = true
  try {
    const t = await tutorialStore.create({
      title: newTitle.value.trim(),
      description: newDesc.value.trim(),
    })
    showNewTutorialDialog.value = false
    router.replace(`/builder/${t.id}`)
  } catch (err) {
    toast.add({
      severity: 'error',
      summary: 'Create failed',
      detail: apiErrorMessage(err),
      life: 5000,
    })
  } finally {
    creating.value = false
  }
}

async function handleSave() {
  try {
    await builder.saveManual()
    toast.add({ severity: 'success', summary: 'Saved', life: 2000 })
  } catch (err: any) {
    toast.add({
      severity: 'error',
      summary: 'Not saved',
      // A 422 from the page-tree check names the block setting it refused, such
      // as an unsafe link (Security model TH-61).
      detail: apiErrorMessage(err) ?? 'The save failed. Try again.',
      life: 8000,
    })
  }
}

function handleUndo() {
  builder.undo()
}
function handleRedo() {
  builder.redo()
}

const savedAgo = computed(() => {
  const ts = builder.localSavedAt
  if (!ts) return ''
  const diff = Math.round((Date.now() - ts) / 1000)
  if (diff < 5) return 'just now'
  if (diff < 60) return `${diff}s ago`
  if (diff < 3600) return `${Math.round(diff / 60)}m ago`
  return `${Math.round(diff / 3600)}h ago`
})

function onBlockAdded(type: string, defaultProps: Record<string, unknown>) {
  builder.addBlock(type, defaultProps)
}

async function submitForReview() {
  if (!tutorialId.value) return
  try {
    await tutorialStore.transition(tutorialId.value, 'submit')
    toast.add({ severity: 'success', summary: 'Submitted for review', life: 3000 })
  } catch {
    toast.add({ severity: 'error', summary: 'Submit failed', life: 3000 })
  }
}

const isPushingLive = ref(false)
async function handlePushLive() {
  const id = tutorialId.value // the tutorial on screen, even if the address changes while saving
  if (!id) return
  isPushingLive.value = true
  try {
    // Publish exactly the version just saved, the one on screen (ADR-0009).
    const versionId = await builder.saveManual()
    if (!versionId) throw new Error('save returned no version')
    await tutorialStore.pushLive(id, versionId)
    toast.add({ severity: 'success', summary: 'Changes pushed to live site', life: 3000 })
  } catch (err: any) {
    const reason = apiErrorMessage(err)
    toast.add({
      severity: 'error',
      summary: 'Push to live failed',
      detail: reason,
      life: reason ? 8000 : 3000,
    })
  } finally {
    isPushingLive.value = false
  }
}
</script>

<template>
  <!-- ── Loading ──────────────────────────────────────────────────────────── -->
  <div v-if="loading" class="fixed inset-0 bg-white flex items-center justify-center z-[1100]">
    <div class="text-center">
      <AppIcon icon="progress_activity" class="text-5xl text-gray-300 animate-spin block mb-4" />
      <p class="text-gray-500 text-sm">Opening builder…</p>
    </div>
  </div>

  <!-- ── Locked modal ─────────────────────────────────────────────────────── -->
  <div
    v-else-if="locked"
    class="fixed inset-0 bg-gray-900/60 backdrop-blur-sm flex items-center justify-center z-[1100]"
  >
    <div class="bg-white rounded-2xl shadow-2xl p-8 max-w-sm w-full mx-4 text-center">
      <AppIcon icon="lock" class="text-5xl text-amber-500 block mb-4" />
      <h2 class="text-xl font-bold text-gray-900 mb-2">Tutorial is locked</h2>
      <p class="text-gray-500 text-sm mb-1">
        Currently being edited by
        <strong class="text-gray-800">{{ builder.lockInfo?.locked_by ?? 'another user' }}</strong>
      </p>
      <p class="text-gray-400 text-xs mb-6">
        Since
        {{ builder.lockInfo?.since ? new Date(builder.lockInfo.since).toLocaleTimeString() : '—' }}
      </p>
      <p class="text-gray-400 text-xs mb-6">Contact an admin to force-release the lock.</p>
      <button
        class="w-full py-2.5 rounded-xl bg-gray-900 text-white text-sm font-medium hover:bg-gray-700 transition-colors"
        @click="router.push('/dashboard')"
      >
        Back to Dashboard
      </button>
    </div>
  </div>

  <!-- ── Lock-lost banner ─────────────────────────────────────────────────── -->
  <div
    v-if="builder.lockLost"
    class="fixed inset-x-0 top-0 z-[60] bg-red-600 text-white px-4 py-3 flex items-center justify-between shadow-lg"
  >
    <div class="flex items-center gap-3">
      <AppIcon icon="lock_open" class="text-xl shrink-0" />
      <span class="text-sm font-medium"
        >Your editing session expired. Save any unsaved work, then
        <button class="underline font-semibold" @click="router.go(0)">refresh</button> to
        resume.</span
      >
    </div>
  </div>

  <!-- ── New tutorial dialog ──────────────────────────────────────────────── -->
  <div
    v-else-if="showNewTutorialDialog"
    class="fixed inset-0 bg-gray-900/60 backdrop-blur-sm flex items-center justify-center z-50"
  >
    <div class="bg-white rounded-2xl shadow-2xl p-8 max-w-md w-full mx-4">
      <h2 class="text-xl font-bold text-gray-900 mb-6">New Tutorial</h2>
      <div class="space-y-4">
        <div>
          <label class="block text-xs font-medium text-gray-600 mb-1.5"
            >Title <span class="text-red-500">*</span></label
          >
          <input
            v-model="newTitle"
            maxlength="200"
            type="text"
            placeholder="e.g. Weather Station Calibration"
            class="w-full px-4 py-2.5 rounded-xl border border-gray-200 focus:outline-none focus:border-blue-400 focus:ring-2 focus:ring-blue-100 text-sm transition-all"
            @keyup.enter="createTutorial"
          />
        </div>
        <div>
          <label class="block text-xs font-medium text-gray-600 mb-1.5">Description</label>
          <textarea
            v-model="newDesc"
            maxlength="2000"
            rows="3"
            placeholder="Brief description of the tutorial…"
            class="w-full px-4 py-2.5 rounded-xl border border-gray-200 focus:outline-none focus:border-blue-400 focus:ring-2 focus:ring-blue-100 text-sm resize-none transition-all"
          />
        </div>
      </div>
      <div class="flex gap-3 mt-6">
        <button
          class="flex-1 py-2.5 rounded-xl border border-gray-200 text-sm text-gray-600 hover:bg-gray-50 transition-colors"
          @click="router.push('/dashboard')"
        >
          Cancel
        </button>
        <button
          :disabled="!newTitle.trim() || creating"
          class="flex-1 py-2.5 rounded-xl bg-gray-900 text-white text-sm font-medium hover:bg-gray-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          @click="createTutorial"
        >
          <AppIcon icon="progress_activity" class="text-[16px] animate-spin mr-1" v-if="creating" />
          {{ creating ? 'Creating…' : 'Create & Open' }}
        </button>
      </div>
    </div>
  </div>

  <!-- ── Builder shell ─────────────────────────────────────────────────────── -->
  <div
    v-else
    class="builder-shell flex flex-col h-screen overflow-hidden bg-gray-100"
    :inert="blocked"
  >
    <!-- Top bar -->
    <header
      class="shrink-0 h-14 bg-white border-b border-gray-200 flex items-center px-4 gap-3 z-20"
    >
      <button
        class="w-8 h-8 rounded-lg flex items-center justify-center text-gray-500 hover:bg-gray-100 transition-colors"
        @click="router.push('/dashboard')"
      >
        <AppIcon icon="arrow_back" size="16" />
      </button>

      <!-- The bar must fit a 1,280 px window (Design Brief DES-19). Below 1,536 px
           the modes show only their icons, below 1,700 px the fonts aren't named, and
           the title is what gives way. -->
      <div class="flex items-center gap-2 mr-auto min-w-0">
        <span
          class="text-sm font-semibold text-gray-900 truncate max-w-xs"
          :title="tutorialStore.current?.title"
        >
          {{ tutorialStore.current?.title ?? 'Untitled' }}
        </span>
        <span
          class="shrink-0 whitespace-nowrap text-xs px-2 py-0.5 rounded-full font-medium"
          :class="{
            'bg-gray-100 text-gray-500': tutorialStore.current?.status === 'draft',
            'bg-yellow-100 text-yellow-700': tutorialStore.current?.status === 'in_review',
            'bg-blue-100 text-blue-700': tutorialStore.current?.status === 'approved',
            'bg-green-100 text-green-700': tutorialStore.current?.status === 'published',
          }"
          >{{ tutorialStore.current?.status?.replace('_', ' ') ?? 'draft' }}</span
        >
        <span
          v-if="builder.isSaving"
          class="shrink-0 text-xs text-gray-400 flex items-center gap-1"
        >
          <AppIcon icon="progress_activity" class="text-[13px] animate-spin" />Saving…
        </span>
        <span
          v-else-if="builder.syncedAt && !builder.isDirty"
          class="shrink-0 text-xs text-gray-400 flex items-center gap-1"
        >
          <AppIcon icon="cloud_done" class="text-[13px] text-green-500" />Saved
        </span>
        <span
          v-else-if="builder.localSavedAt && builder.syncedAt === null"
          class="text-xs text-amber-500 flex items-center gap-1"
          :title="`Last local save: ${savedAgo}`"
        >
          <span class="w-1.5 h-1.5 rounded-full bg-amber-400 shrink-0" />Saved locally
          {{ savedAgo }}
        </span>
      </div>

      <div class="flex items-center gap-1 border-r border-gray-200 pr-3 mr-1">
        <button
          :disabled="!builder.undoStack.length"
          class="w-8 h-8 rounded-lg flex items-center justify-center text-gray-500 hover:bg-gray-100 disabled:opacity-30 transition-colors"
          title="Undo (Ctrl+Z)"
          @click="handleUndo"
        >
          <AppIcon icon="undo" size="24" />
        </button>
        <button
          :disabled="!builder.redoStack.length"
          class="w-8 h-8 rounded-lg flex items-center justify-center text-gray-500 hover:bg-gray-100 disabled:opacity-30 transition-colors"
          title="Redo (Ctrl+Y)"
          @click="handleRedo"
        >
          <AppIcon icon="redo" size="24" />
        </button>
      </div>

      <button
        class="shrink-0 h-8 px-2 rounded-lg text-sm font-medium text-gray-600 hover:bg-gray-100 transition-colors"
        title="Title, web address, track, difficulty, tags and description"
        @click="showDetails = true"
      >
        Details
      </button>

      <button
        class="w-8 h-8 rounded-lg flex items-center justify-center transition-colors"
        :class="showVersions ? 'bg-blue-100 text-blue-600' : 'text-gray-500 hover:bg-gray-100'"
        title="Version history"
        @click="showVersions = !showVersions"
      >
        <AppIcon icon="history" size="24" />
      </button>

      <button
        class="w-8 h-8 rounded-lg flex items-center justify-center transition-colors text-gray-500 hover:bg-gray-100"
        title="Asset library"
        @click="showAssetLibrary = true"
      >
        <AppIcon icon="photo_library_outline" size="24" />
      </button>

      <div class="flex items-center gap-1 bg-gray-100 rounded-lg p-1">
        <button
          v-for="mode in ['edit', 'preview', 'mobile'] as const"
          :key="mode"
          class="px-2 min-[1536px]:px-4 py-1 rounded-md text-xs font-medium transition-colors capitalize"
          :title="mode"
          :class="
            ui.previewMode === mode
              ? 'bg-white shadow-sm text-gray-900'
              : 'text-gray-500 hover:text-gray-700'
          "
          @click="updateDrawerState(mode)"
        >
          <div class="flex gap-3 items-center">
            <AppIcon v-if="mode == 'edit'" icon="edit_outline" size="24" />

            <AppIcon v-else-if="mode == 'preview'" icon="visibility_outline" size="24" />

            <AppIcon v-else-if="mode == 'mobile'" icon="smartphone_outline" size="24" />

            <p class="max-[1536px]:sr-only">{{ mode }}</p>
          </div>
        </button>
      </div>

      <!-- Canvas max-width -->
      <div class="flex items-center gap-1.5 border-r border-gray-200 pr-3">
        <AppIcon icon="width" class="text-[15px] text-gray-400" />
        <input
          :value="builder.pageTree.canvas_max_width ?? ''"
          type="text"
          placeholder="max-width…"
          title="Tutorial canvas max width (e.g. 860px, 70ch)"
          class="w-20 min-[1536px]:w-24 px-2 py-1 text-xs rounded-lg border border-gray-200 focus:outline-none focus:border-blue-400 transition-colors"
          @input="builder.setCanvasMaxWidth(($event.target as HTMLInputElement).value)"
        />
      </div>

      <button
        class="flex items-center gap-1.5 rounded-lg px-2 h-8 transition-colors"
        :class="
          showFontExplorer ? 'bg-indigo-100 text-indigo-600' : 'text-gray-500 hover:bg-gray-100'
        "
        :title="
          themeFonts.dropped
            ? 'Font Pairing Explorer: a font of this tutorial is no longer offered'
            : 'Font Pairing Explorer'
        "
        @click="showFontExplorer = !showFontExplorer"
      >
        <AppIcon icon="font_download_outline" size="24" class="min-[1536px]:mx-3" />
        <AppIcon
          v-if="themeFonts.dropped"
          icon="warning_outline"
          size="16"
          class="text-st-warning"
        />

        <template v-if="themeFonts.heading || themeFonts.body">
          <span
            class="max-[1700px]:hidden text-xs font-semibold text-violet-700 bg-violet-50 border border-violet-200 rounded-xl p-[8px] leading-none"
            >H · {{ themeFonts.heading ?? '—' }}</span
          >
          <span
            class="max-[1700px]:hidden text-xs font-semibold text-sky-700 bg-sky-50 border border-sky-200 rounded-xl p-[8px] leading-none"
            >B · {{ themeFonts.body ?? '—' }}</span
          >
        </template>
      </button>

      <VBtn
        flat
        density="compact"
        class="p-[15px] rounded-lg bg-gray-900 text-white text-sm font-medium hover:bg-gray-700 transition-colors"
        :disabled="builder.isSaving"
        @click="handleSave"
      >
        <template #append>
          <AppIcon icon="save_outline" size="20" />
        </template>

        Save</VBtn
      >

      <VBtn
        variant="tonal"
        density="compact"
        v-if="
          auth.hasRole('author', 'editor', 'admin') && tutorialStore.current?.status === 'draft'
        "
        class="p-[15px] rounded-lg border border-blue-200 text-blue-600 text-sm font-medium hover:bg-blue-50 transition-colors"
        @click="submitForReview"
      >
        <template #append>
          <AppIcon icon="rate_review_outline" size="16" />
        </template>

        Submit for Review</VBtn
      >

      <VBtn
        density="compact"
        :loading="isPushingLive"
        v-if="tutorialStore.current?.status === 'published'"
        class="p-[15px] rounded-lg bg-green-600 text-white text-sm font-medium hover:bg-green-700 transition-colors"
        @click="handlePushLive"
      >
        <template #append>
          <AppIcon icon="cloud_upload_outline" size="16" />
        </template>
        Push to live
      </VBtn>
    </header>

    <!-- Body: palette | canvas | sidebar -->
    <VLayout class="relative flex-1 overflow-hidden">
      <!-- Left palette componentDrawer -->
      <!-- <BuilderPalette
        v-if="ui.previewMode === 'edits'"
        @add-block="onBlockAdded"
      /> -->

      <BuilderPalette @add-block="onBlockAdded" />

      <!-- Canvas -->
      <VMain class="overflow-y-auto bg-gray-100">
        <div class="p-4" @click.self="ui.selectBlock(null)">
          <div
            class="mx-auto tutorial-canvas"
            :style="{
              maxWidth:
                ui.previewMode === 'mobile'
                  ? '375px'
                  : (builder.pageTree.canvas_max_width ?? undefined),
              '--tutorial-heading-font': tutorialStore.current?.theme?.heading_font ?? undefined,
              '--tutorial-body-font': tutorialStore.current?.theme?.body_font ?? undefined,
            }"
            @click.self="ui.selectBlock(null)"
          >
            <!-- Empty state -->
            <div
              v-if="builder.pageTree.layout.length === 0 && ui.previewMode === 'edit'"
              class="flex flex-col items-center justify-center h-full text-center py-24"
            >
              <AppIcon icon="dashboard_customize" class="text-6xl text-gray-200 block mb-4" />
              <p class="text-gray-400 font-medium">
                Click a component from the left panel to add it
              </p>
              <p class="text-gray-300 text-sm mt-1">Then drag the handle to reorder</p>
            </div>

            <!-- Block list -->
            <div class="space-y-2">
              <!-- The preview leaves out hidden blocks, as readers get the page (BLD-10) -->
              <div
                v-for="(block, index) in builder.pageTree.layout"
                v-show="block.visible || ui.previewMode === 'edit'"
                :key="block.id"
                class="block-row"
                :class="{
                  'opacity-40': dragIndex === index,
                  'drag-over': dragOverIndex === index && dragIndex !== index,
                }"
                :draggable="ui.previewMode === 'edit'"
                @dragstart="onDragStart(index)"
                @dragover="onDragOver($event, index)"
                @drop="onDrop($event, index)"
                @dragend="onDragEnd"
              >
                <BuilderBlock
                  :block="block"
                  :selected="ui.selectedId === block.id"
                  :preview="ui.previewMode !== 'edit'"
                  @select="ui.selectBlock(block.id)"
                  @remove="builder.removeBlock(block.id)"
                />
              </div>
            </div>
          </div>
          <!-- end canvas max-width wrapper -->
        </div>
      </VMain>

      <!-- Right: version panel OR property sidebar -->
      <BuilderVersionPanel
        v-if="showVersions && tutorialId"
        :tutorial-id="tutorialId"
        @close="showVersions = false"
        @restored="showVersions = false"
      />
      <!-- <BlockDrawer v-if="openDrawer && ui.previewMode === 'edit'" /> -->
      <BlockDrawer />
    </VLayout>
  </div>

  <BuilderRecoveryModal />

  <FontPairingExplorer v-model="showFontExplorer" />

  <TutorialDetailsPanel v-model="showDetails" />

  <AssetPickerDialog v-model="showAssetLibrary" browse-only />
</template>

<style scoped>
.builder-shell {
  font-family: var(--font-family, 'Inter', sans-serif);
}

.block-row {
  transition: opacity 0.15s;
}

.block-row.drag-over {
  border-top: 2px solid #3b82f6;
  margin-top: -2px;
}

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
</style>
