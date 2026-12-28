<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["author", "editor", "admin"] } }
</route>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useToast } from 'primevue/usetoast'
import { useIntervalFn, useNow } from '@vueuse/core'
import { useFontPairingStore } from '@/stores/fontPairing'
import { loadAllFonts } from '@/utils/tutorialFonts'
import { openQuestion, useConfirm } from '@/composables/useConfirm'
import { useBuilderStore } from '@/stores/builder'
import { useBuilderUIStore } from '@/stores/builderUI'
import { useTutorialStore } from '@/stores/tutorial'
import { useAuthStore } from '@/stores/auth'
import { apiErrorMessage, problemKind } from '@/utils/apiError'
import { whoSaved } from '@/utils/newerVersion'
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
const confirm = useConfirm()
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
  const name = (s?: string | null) => s?.split(',')[0].replace(/'/g, '').trim() ?? null
  return { heading: name(theme?.heading_font), body: name(theme?.body_font) }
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
  // Everywhere on the page, text fields included, instead of the browser's own
  if ((e.ctrlKey || e.metaKey) && !e.altKey && !e.shiftKey && e.key.toLowerCase() === 's') {
    e.preventDefault()
    const can = tutorialId.value && !blocked.value && !builder.isSaving && !openQuestion.value
    if (can && !e.repeat) handleSave()
    return
  }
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

onBeforeUnmount(() => {
  opening++
  builder.setInputBlocked(false)
  window.removeEventListener('keydown', onKeydown)
  window.removeEventListener('pagehide', releaseLockOnLeaving)
  // Not awaited: on a slow connection the next tutorial is open by the time the
  // answer comes, and the reset would empty it.
  if (!locked.value && !isNew.value) void builder.releaseLock()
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

/** Saves; if there is a newer version than the page was made from, asks first. */
async function save(): Promise<string | undefined> {
  const id = builder.tutorialId
  try {
    return await builder.saveManual()
  } catch (err) {
    const newer = builder.newerVersion
    if (!newer) throw err
    const yes = await confirm({
      title: 'A newer version was saved',
      message:
        `Since you opened this page, ${whoSaved(newer, auth.user?.id)}. If you save, yours ` +
        'becomes the newest version. The other one stays under Versions, where you can compare them.',
      accept: 'Save mine on top',
      cancel: 'Not now',
      danger: true,
    })
    if (!yes || builder.tutorialId !== id) throw err
    return await builder.saveManual(undefined, true)
  }
}

async function handleSave() {
  try {
    await save()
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

const now = useNow({ scheduler: tick => useIntervalFn(tick, 10_000) })
const savedAgo = computed(() => {
  const ts = builder.localSavedAt
  if (!ts) return ''
  const diff = Math.round((now.value.getTime() - ts) / 1000)
  if (diff < 5) return 'just now'
  if (diff < 60) return `${diff}s ago`
  if (diff < 3600) return `${Math.round(diff / 60)}m ago`
  return `${Math.round(diff / 3600)}h ago`
})

function onBlockAdded(type: string, defaultProps: Record<string, unknown>) {
  builder.addBlock(type, defaultProps)
}

const submitting = ref(false)
async function submitForReview() {
  const id = tutorialId.value // the tutorial on screen, as in handlePushLive
  if (!id || submitting.value) return
  submitting.value = true
  try {
    // The server submits the latest saved version, so what is on screen is
    // saved first (APD FLOW-8). If that fails, nothing is submitted.
    await savesFinished()
    if (builder.tutorialId !== id) return
    if (builder.isDirty) await save()
    await tutorialStore.transition(id, 'submit')
    toast.add({ severity: 'success', summary: 'Submitted for review', life: 3000 })
  } catch (err: any) {
    const reason = apiErrorMessage(err)
    toast.add({
      severity: 'error',
      summary: 'Not submitted',
      detail: reason ?? 'Your changes are kept in this browser. Try again.',
      life: 8000,
    })
  } finally {
    submitting.value = false
  }
}

const isPushingLive = ref(false)
async function handlePushLive() {
  const id = tutorialId.value // the tutorial on screen, even if the address changes while saving
  if (!id) return
  isPushingLive.value = true
  try {
    // Publish exactly the version just saved, the one on screen (ADR-0009).
    const versionId = await save()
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
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path
            d="M10 19l-7-7m0 0l7-7m-7 7h18"
            stroke-linecap="round"
            stroke-linejoin="round"
            stroke-width="2"
          />
        </svg>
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
          v-else-if="builder.notKept && builder.isDirty"
          class="text-xs text-red-700 flex items-center gap-1"
          role="alert"
          title="The browser's storage is full or switched off, so a crash would lose your changes."
        >
          <AppIcon icon="warning" class="text-[13px]" />Not kept on this device: save now
        </span>
        <span
          v-else-if="builder.saveFailed && builder.isDirty"
          class="shrink-0 text-xs text-red-700 flex items-center gap-1"
          title="Your changes are kept only in this browser, on this device."
        >
          <AppIcon icon="warning" class="text-[13px]" />Save failed: try again
        </span>
        <span
          v-else-if="builder.localSavedAt && builder.syncedAt === null"
          class="shrink-0 whitespace-nowrap text-xs text-amber-700 flex items-center gap-1"
          :title="`Not saved to the site yet. Kept only in this browser, on this device, ${savedAgo}.`"
        >
          <span class="w-1.5 h-1.5 rounded-full bg-amber-400 shrink-0" />Unsaved
          <span class="hidden 2xl:inline">· kept on this device {{ savedAgo }}</span>
        </span>
      </div>

      <div class="flex items-center gap-1 border-r border-gray-200 pr-3 mr-1">
        <button
          :disabled="!builder.undoStack.length"
          class="w-8 h-8 rounded-lg flex items-center justify-center text-gray-500 hover:bg-gray-100 disabled:opacity-30 transition-colors"
          title="Undo (Ctrl+Z)"
          @click="handleUndo"
        >
          <svg class="h-6 w-6" viewBox="0 0 24 24">
            <path d="M0 0h24v24H0z" fill="none" />
            <path
              fill="currentColor"
              d="M12.5 8c-2.65 0-5.05.99-6.9 2.6L3.71 8.71C3.08 8.08 2 8.52 2 9.41V15c0 .55.45 1 1 1h5.59c.89 0 1.34-1.08.71-1.71l-1.91-1.91c1.39-1.16 3.16-1.88 5.12-1.88c3.16 0 5.89 1.84 7.19 4.5c.27.56.91.84 1.5.64c.71-.23 1.07-1.04.75-1.72C20.23 10.42 16.65 8 12.5 8"
            />
          </svg>
        </button>
        <button
          :disabled="!builder.redoStack.length"
          class="w-8 h-8 rounded-lg flex items-center justify-center text-gray-500 hover:bg-gray-100 disabled:opacity-30 transition-colors"
          title="Redo (Ctrl+Y)"
          @click="handleRedo"
        >
          <svg class="h-6 w-6" viewBox="0 0 24 24">
            <path d="M0 0h24v24H0z" fill="none" />
            <path
              fill="currentColor"
              d="M18.4 10.6C16.55 8.99 14.15 8 11.5 8c-4.16 0-7.74 2.42-9.44 5.93c-.32.67.04 1.47.75 1.71c.59.2 1.23-.08 1.5-.64c1.3-2.66 4.03-4.5 7.19-4.5c1.95 0 3.73.72 5.12 1.88l-1.91 1.91c-.63.63-.19 1.71.7 1.71H21c.55 0 1-.45 1-1V9.41c0-.89-1.08-1.34-1.71-.71z"
            />
          </svg>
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
        <svg class="h-6 w-6" viewBox="0 0 24 24">
          <path d="M0 0h24v24H0z" fill="none" />
          <g fill="none">
            <circle cx="12" cy="12" r="9" fill="currentColor" opacity=".16" />
            <path
              stroke="currentColor"
              stroke-linecap="round"
              stroke-linejoin="round"
              stroke-width="2"
              d="M5.636 18.364A9 9 0 1 0 3 12.004V14"
            />
            <path
              stroke="currentColor"
              stroke-linecap="round"
              stroke-linejoin="round"
              stroke-width="2"
              d="m1 12l2 2l2-2m6-4v5h5"
            />
          </g>
        </svg>
      </button>

      <button
        class="w-8 h-8 rounded-lg flex items-center justify-center transition-colors text-gray-500 hover:bg-gray-100"
        title="Asset library"
        @click="showAssetLibrary = true"
      >
        <svg class="h-6 w-6" viewBox="0 0 24 24">
          <path d="M0 0h24v24H0z" fill="none" />
          <path
            fill="currentColor"
            fill-rule="evenodd"
            d="M8.672 7.542h6.656c3.374 0 5.062 0 6.01.987s.724 2.511.278 5.56l-.422 2.892c-.35 2.391-.525 3.587-1.422 4.303s-2.22.716-4.867.716h-5.81c-2.646 0-3.97 0-4.867-.716s-1.072-1.912-1.422-4.303l-.422-2.892c-.447-3.049-.67-4.573.278-5.56s2.636-.987 6.01-.987M8 18c0-.414.373-.75.833-.75h6.334c.46 0 .833.336.833.75s-.373.75-.833.75H8.833c-.46 0-.833-.336-.833-.75"
            clip-rule="evenodd"
          />
          <path
            fill="currentColor"
            d="M8.51 2h6.98c.233 0 .41 0 .567.015c1.108.109 2.014.775 2.399 1.672H5.544c.385-.897 1.292-1.563 2.4-1.672C8.099 2 8.278 2 8.51 2"
            opacity=".4"
          />
          <path
            fill="currentColor"
            d="M6.31 4.723c-1.39 0-2.53.84-2.91 1.953l-.024.07a8 8 0 0 1 1.232-.253c1.08-.138 2.446-.138 4.032-.138h6.892c1.586 0 2.952 0 4.032.138c.42.054.834.133 1.232.253l-.023-.07c-.38-1.114-1.52-1.953-2.911-1.953z"
            opacity=".7"
          />
        </svg>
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
            <svg v-if="mode == 'edit'" class="size-6" viewBox="0 0 24 24">
              <path d="M0 0h24v24H0z" fill="none" />
              <path
                fill="currentColor"
                d="M5 19h1.425L16.2 9.225L14.775 7.8L5 17.575zm-1 2q-.425 0-.712-.288T3 20v-2.425q0-.4.15-.763t.425-.637L16.2 3.575q.3-.275.663-.425t.762-.15t.775.15t.65.45L20.425 5q.3.275.437.65T21 6.4q0 .4-.138.763t-.437.662l-12.6 12.6q-.275.275-.638.425t-.762.15zM19 6.4L17.6 5zm-3.525 2.125l-.7-.725L16.2 9.225z"
              />
            </svg>

            <svg v-else-if="mode == 'preview'" class="size-6" viewBox="0 0 48 48">
              <path d="M0 0h48v48H0z" fill="none" />
              <defs>
                <mask id="SVG544unEnd">
                  <g fill="#555" stroke="#fff" stroke-linejoin="round" stroke-width="4">
                    <path
                      d="M24 36c11.046 0 20-12 20-12s-8.954-12-20-12S4 24 4 24s8.954 12 20 12Z"
                    />
                    <path d="M24 29a5 5 0 1 0 0-10a5 5 0 0 0 0 10Z" />
                  </g>
                </mask>
              </defs>
              <path fill="currentColor" d="M0 0h48v48H0z" mask="url(#SVG544unEnd)" />
            </svg>

            <svg v-else-if="mode == 'mobile'" class="size-6" viewBox="0 0 1024 1024">
              <path d="M0 0h1024v1024H0z" fill="none" />
              <path
                fill="currentColor"
                d="M744 64H280c-35.3 0-64 28.7-64 64v768c0 35.3 28.7 64 64 64h464c35.3 0 64-28.7 64-64V128c0-35.3-28.7-64-64-64m-8 824H288V136h448z"
              />
              <path
                fill="currentColor"
                fill-opacity=".15"
                d="M288 888h448V136H288zm224-142c22.1 0 40 17.9 40 40s-17.9 40-40 40s-40-17.9-40-40s17.9-40 40-40"
              />
              <path fill="currentColor" d="M472 786a40 40 0 1 0 80 0a40 40 0 1 0-80 0" />
            </svg>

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
        title="Font Pairing Explorer"
        @click="showFontExplorer = !showFontExplorer"
      >
        <svg class="h-6 w-6 min-[1536px]:mx-3" viewBox="0 0 24 24">
          <path d="M0 0h24v24H0z" fill="none" />
          <path
            fill="currentColor"
            d="M4 20h16V4H4zm7.07-14.5h1.86l5.11 13h-2.09l-1.14-3H9.17l-1.12 3H5.96zM12 7.98L9.93 13.5h4.14z"
            opacity=".3"
          />
          <path
            fill="currentColor"
            d="M9.17 15.5h5.64l1.14 3h2.09l-5.11-13h-1.86l-5.11 13h2.09zM12 7.98l2.07 5.52H9.93zM20 2H4c-1.1 0-2 .9-2 2v16c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2m0 18H4V4h16z"
          />
        </svg>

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
          <svg class="h-5 w-5" viewBox="0 0 24 24">
            <path d="M0 0h24v24H0z" fill="none" />
            <g fill="none">
              <path
                fill="currentColor"
                fill-opacity=".25"
                fill-rule="evenodd"
                d="M3.879 3.879C3 4.757 3 6.172 3 9v6c0 2.828 0 4.243.879 5.121c.642.642 1.57.815 3.125.862Q7 20.54 7 20v-1c0-1.886 0-2.828.586-3.414S9.114 15 11 15h1c1.886 0 2.828 0 3.414.586S16 17.114 16 19v1q.001.55-.004.998c2.178-.012 3.356-.108 4.125-.877C21 19.243 21 17.828 21 15V7.828c0-.408 0-.613-.076-.796s-.22-.329-.51-.618l-2.828-2.828c-.29-.29-.434-.434-.617-.51C16.784 3 16.58 3 16.171 3H9c-2.828 0-4.243 0-5.121.879"
                clip-rule="evenodd"
              />
              <path
                stroke="currentColor"
                stroke-width="1.2"
                d="M16 21v-2c0-1.886 0-2.828-.586-3.414S13.886 15 12 15h-1c-1.886 0-2.828 0-3.414.586S7 17.114 7 19v2"
              />
              <path stroke="currentColor" stroke-linecap="round" stroke-width="1.2" d="M7 8h5" />
              <path
                stroke="currentColor"
                stroke-width="1.2"
                d="M3 9c0-2.828 0-4.243.879-5.121C4.757 3 6.172 3 9 3h7.172c.408 0 .613 0 .796.076s.329.22.618.51l2.828 2.828c.29.29.434.434.51.618c.076.183.076.388.076.796V15c0 2.828 0 4.243-.879 5.121C19.243 21 17.828 21 15 21H9c-2.828 0-4.243 0-5.121-.879C3 19.243 3 17.828 3 15z"
              />
            </g>
          </svg>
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
        :loading="submitting"
        @click="submitForReview"
      >
        <template #append>
          <svg class="h-4 w-4" viewBox="0 0 24 24">
            <path d="M0 0h24v24H0z" fill="none" />
            <g
              fill="none"
              stroke="currentColor"
              stroke-linecap="round"
              stroke-linejoin="round"
              stroke-width="1.5"
            >
              <path
                d="M20 13V5.749a.6.6 0 0 0-.176-.425l-3.148-3.148A.6.6 0 0 0 16.252 2H4.6a.6.6 0 0 0-.6.6v18.8a.6.6 0 0 0 .6.6H14"
              />
              <path d="M16 2v3.4a.6.6 0 0 0 .6.6H20m-4 13h6m0 0l-3-3m3 3l-3 3" />
            </g>
          </svg>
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
          <svg class="h-4 w-4" viewBox="0 0 24 24">
            <path d="M0 0h24v24H0z" fill="none" />
            <path
              fill="currentColor"
              d="M19.35 10.04A7.49 7.49 0 0 0 12 4C9.11 4 6.6 5.64 5.35 8.04A5.994 5.994 0 0 0 0 14c0 3.31 2.69 6 6 6h13c2.76 0 5-2.24 5-5 0-2.64-2.05-4.78-4.65-4.96zM13 13v4h-2v-4H8l4-4 4 4h-3z"
            />
          </svg>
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
        <div class="p-4 page-content" @click.self="ui.selectBlock(null)">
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
                  'drag-below': dragIndex !== null && dragIndex < index,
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
/* A block dragged down lands under the one it is dropped on */
.block-row.drag-over.drag-below {
  border-top: 0;
  border-bottom: 2px solid #3b82f6;
  margin-top: 0;
  margin-bottom: -2px;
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
