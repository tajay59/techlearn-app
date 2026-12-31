<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["author", "editor", "admin"] } }
</route>

<script setup lang="ts">
import { calmMotion } from '@/utils/calmMotion'
import { ref, computed, watch, nextTick, onMounted, onBeforeUnmount, provide } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useIntervalFn, useNow } from '@vueuse/core'
import { openQuestion, useConfirm } from '@/composables/useConfirm'
import { pageViewKey } from '@/composables/usePageView'
import { useToast } from '@/composables/useToast'
import { useFontPairingStore } from '@/stores/fontPairing'
import { droppedFont, fontName, loadAllFonts } from '@/utils/tutorialFonts'
import { useBuilderStore } from '@/stores/builder'
import { useBuilderUIStore } from '@/stores/builderUI'
import { useTutorialStore } from '@/stores/tutorial'
import { useAuthStore } from '@/stores/auth'
import { apiErrorMessage, problemKind } from '@/utils/apiError'
import { whoSaved } from '@/utils/newerVersion'
import { blockKind, blockTitle } from '@/utils/blockTitle'
import { objectId } from '@/utils/objectId'
import type { AnyBlock } from '@/types/tutorial'
import BuilderPalette from '@/components/builder/BuilderPalette.vue'
import BuilderBlock from '@/components/builder/BuilderBlock.vue'
import PageBlocks from '@/components/viewer/PageBlocks.vue'
import BuilderVersionPanel from '@/components/builder/BuilderVersionPanel.vue'
import BuilderRecoveryModal from '@/components/builder/BuilderRecoveryModal.vue'
import FontPairingExplorer from '@/components/builder/FontPairingExplorer.vue'
import AssetPickerDialog from '@/components/shared/AssetPickerDialog.vue'
import BlockDrawer from '@/components/builder/BlockDrawer.vue'
import TutorialDetailsPanel from '@/components/builder/TutorialDetailsPanel.vue'
import StatusChip from '@/components/shared/StatusChip.vue'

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

const PHONE = 375 // px, the width of a small phone
provide(
  pageViewKey,
  computed(() => ({
    width: ui.previewMode === 'mobile' ? PHONE : undefined,
    editing: ui.previewMode === 'edit',
  })),
)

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

const MODES = {
  edit: 'edit_outline',
  preview: 'visibility_outline',
  mobile: 'smartphone_outline',
} as const

const updateDrawerState = (mode: 'edit' | 'preview' | 'mobile') => {
  ui.previewMode = mode

  if (mode == 'edit') componentDrawer.value = true
  else componentDrawer.value = false
}

// In a narrow window the list of components is shut, and opens over the page.
const addButton = ref<HTMLButtonElement | null>(null)
async function openPalette() {
  componentDrawer.value = true
  await nextTick()
  document.querySelector<HTMLElement>('#components button')?.focus()
  const stop = watch(componentDrawer, async () => {
    stop()
    await nextTick()
    addButton.value?.focus()
  })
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

// ── Blocks without the mouse ─────────────────────────────────────────────────
const spoken = ref('') // what a screen reader is told
/** Emptied first: the same words twice are only read once. */
async function say(words: string) {
  spoken.value = ''
  await nextTick()
  spoken.value = words
}

const submitting = ref(false)
const rowOf = (id: string) =>
  document.querySelector<HTMLElement>(`.block-row [data-block-id="${CSS.escape(id)}"]`)
const placeOf = (id: string) => builder.pageTree.layout.findIndex(b => b.id === id)

/** "Heading Wire it up", as its bar names it. */
function nameOf(block: AnyBlock) {
  const [kind, words] = [blockKind(block), blockTitle(block)]
  return words === kind ? kind : `${kind} “${words.slice(0, 60)}”`
}

async function show(id: string) {
  await nextTick()
  const calm = calmMotion()
  rowOf(id)?.scrollIntoView({ behavior: calm ? 'auto' : 'smooth', block: 'nearest' })
}

/** After the selected block, or at the end; then it is selected and in view. */
async function onBlockAdded(type: string, defaultProps: Record<string, unknown>) {
  const id = builder.addBlock(type, defaultProps, ui.selectedId)
  if (!id) return
  ui.selectBlock(id)
  const place = placeOf(id)
  void say(
    `${blockKind(builder.pageTree.layout[place])} added, ${place + 1} of ${builder.pageTree.layout.length}`,
  )
  await show(id)
}

async function moveBy(id: string, by: -1 | 1) {
  const from = placeOf(id)
  const to = from + by
  const count = builder.pageTree.layout.length
  if (blocked.value || from === -1 || to < 0 || to >= count) return
  builder.moveBlock(from, to)
  void say(`${nameOf(builder.pageTree.layout[to])} moved to ${to + 1} of ${count}`)
  await show(id)
  // Moving it on the page takes the focus away: the same button again, or the
  // other one at the top and the bottom.
  const button = (way: number) =>
    rowOf(id)?.querySelector<HTMLButtonElement>(`[data-move="${way}"]:not(:disabled)`)
  ;(button(by) ?? button(-by))?.focus({ preventScroll: true })
}

function onBlockKey(e: KeyboardEvent, id: string) {
  if (!e.altKey || e.ctrlKey || e.metaKey || ui.previewMode !== 'edit') return
  if (e.key !== 'ArrowUp' && e.key !== 'ArrowDown') return
  const on = e.target as HTMLElement
  if (/^(INPUT|TEXTAREA|SELECT)$/.test(on.tagName) || on.isContentEditable) return
  e.preventDefault()
  void moveBy(id, e.key === 'ArrowUp' ? -1 : 1)
}

watch(
  () => ui.copied,
  async copy => {
    if (!copy) return
    const place = placeOf(copy.id)
    const done = `${nameOf(copy)} duplicated`
    if (place === -1) return say(done) // inside another block, beside the first
    void say(`${done}, the copy is ${place + 1} of ${builder.pageTree.layout.length}`)
    ui.selectBlock(copy.id)
    await show(copy.id)
    rowOf(copy.id)?.querySelector<HTMLElement>('[data-edit]')?.focus({ preventScroll: true })
  },
)

watch(
  () => ui.removed,
  async now => {
    if (!now) return
    void say('Block removed. Ctrl+Z brings it back.')
    await nextTick()
    // After the drawer has given back the focus, if the block was removed there
    requestAnimationFrame(() => {
      if (now.next) rowOf(now.next)?.querySelector<HTMLElement>('[data-edit]')?.focus()
    })
  },
)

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
  <div v-if="loading" class="fixed inset-0 z-[1100] grid place-items-center bg-b-surface">
    <p class="flex items-center gap-2 text-[14px] text-b-muted" role="status">
      <AppIcon icon="progress_activity" size="18" class="animate-spin motion-reduce:animate-none" />
      Opening builder…
    </p>
  </div>

  <!-- ── Locked ───────────────────────────────────────────────────────────── -->
  <main
    v-else-if="locked"
    class="fixed inset-0 z-[1100] grid place-items-center overflow-auto bg-b-surface p-4"
  >
    <div class="panel w-full max-w-sm p-6">
      <h1 class="display flex items-center gap-2 text-[20px] font-semibold">
        <AppIcon icon="lock" size="20" class="text-st-warning" />Tutorial is locked
      </h1>
      <p class="mt-3 text-[14px] leading-6 text-b-ink2">
        Currently being edited by
        <strong class="font-semibold text-b-ink">{{
          builder.lockInfo?.locked_by ?? 'another user'
        }}</strong>
      </p>
      <p class="mt-1 font-mono text-[12.5px] text-b-muted">
        Since
        {{ builder.lockInfo?.since ? new Date(builder.lockInfo.since).toLocaleTimeString() : '—' }}
      </p>
      <p class="mt-4 text-[14px] leading-6 text-b-muted">
        Contact an admin to force-release the lock.
      </p>
      <button type="button" class="btn btn-primary mt-5 w-full" @click="router.push('/dashboard')">
        Back to Dashboard
      </button>
    </div>
  </main>

  <!-- ── New tutorial ─────────────────────────────────────────────────────── -->
  <main v-if="showNewTutorialDialog" class="grid min-h-screen place-items-center bg-b-surface p-4">
    <form class="panel w-full max-w-md p-6" @submit.prevent="createTutorial">
      <h1 class="display text-[20px] font-semibold">New Tutorial</h1>
      <label class="field-label mt-5" for="new-title"
        >Title <span class="text-st-danger" aria-hidden="true">*</span></label
      >
      <input
        id="new-title"
        v-model="newTitle"
        maxlength="200"
        type="text"
        required
        placeholder="e.g. Weather Station Calibration"
        class="field"
      />
      <label class="field-label mt-4" for="new-description">Description</label>
      <textarea
        id="new-description"
        v-model="newDesc"
        maxlength="2000"
        rows="3"
        placeholder="Brief description of the tutorial…"
        class="field resize-none"
      />
      <div class="mt-6 flex justify-end gap-2">
        <button type="button" class="btn" @click="router.push('/dashboard')">Cancel</button>
        <button type="submit" class="btn btn-primary" :disabled="!newTitle.trim() || creating">
          {{ creating ? 'Creating…' : 'Create & Open' }}
        </button>
      </div>
    </form>
  </main>

  <!-- ── Builder shell ─────────────────────────────────────────────────────── -->
  <div
    v-else
    class="builder-shell flex h-screen flex-col overflow-hidden bg-b-surface text-b-ink"
    :inert="blocked"
  >
    <!-- The builder stays in view under this: the reader is asked to save first. -->
    <div
      v-if="builder.lockLost"
      class="z-30 flex shrink-0 items-center gap-2.5 bg-st-danger px-4 py-2.5 text-b-card"
      role="alert"
    >
      <AppIcon icon="lock_open" size="20" class="shrink-0" />
      <span class="text-[14px] font-medium"
        >Your editing session expired. Save any unsaved work, then
        <button type="button" class="cursor-pointer font-semibold underline" @click="router.go(0)">
          refresh
        </button>
        to resume.</span
      >
    </div>

    <!-- The bar must fit a 1,280 px window (Design Brief DES-19). Below 1,536 px
         the modes show only their icons, below 1,700 px the fonts aren't named, and
         the title is what gives way. In a narrower window, or zoomed in, the title
         has a line to itself and the rest wraps under it. -->
    <header
      class="z-20 flex min-h-14 shrink-0 items-center gap-1 border-b border-b-border bg-b-card px-2 py-1 max-[1200px]:flex-wrap max-[1200px]:gap-y-1.5"
    >
      <button
        type="button"
        class="btn-icon"
        title="Back to Dashboard"
        @click="router.push('/dashboard')"
      >
        <AppIcon icon="arrow_back" size="20" />
      </button>

      <div
        class="mr-auto flex min-w-0 items-center gap-2.5 pl-1 max-[1200px]:basis-[calc(100%-3rem)]"
      >
        <h1
          class="max-w-xs truncate text-[14px] font-semibold max-[1200px]:max-w-none"
          :title="tutorialStore.current?.title"
        >
          {{ tutorialStore.current?.title ?? 'Untitled' }}
        </h1>
        <StatusChip class="shrink-0" :status="tutorialStore.current?.status ?? 'draft'" />
        <span class="contents" role="status">
          <span
            v-if="builder.isSaving"
            class="flex shrink-0 items-center gap-1 text-[12.5px] text-b-muted"
          >
            <AppIcon
              icon="progress_activity"
              size="14"
              class="animate-spin motion-reduce:animate-none"
            />Saving…
          </span>
          <span
            v-else-if="builder.syncedAt && !builder.isDirty"
            class="flex shrink-0 items-center gap-1 text-[12.5px] text-b-muted"
          >
            <AppIcon icon="cloud_done" size="15" class="text-st-success" />Saved
          </span>
          <span
            v-else-if="builder.notKept && builder.isDirty"
            class="flex items-center gap-1 text-[12.5px] text-st-danger"
            role="alert"
            title="The browser's storage is full or switched off, so a crash would lose your changes."
          >
            <AppIcon icon="warning" size="14" />Not kept on this device: save now
          </span>
          <span
            v-else-if="builder.saveFailed && builder.isDirty"
            class="flex shrink-0 items-center gap-1 text-[12.5px] text-st-danger"
            title="Your changes are kept only in this browser, on this device."
          >
            <AppIcon icon="warning" size="14" />Save failed: try again
          </span>
          <span
            v-else-if="builder.localSavedAt && builder.syncedAt === null"
            class="flex shrink-0 items-center gap-1.5 whitespace-nowrap text-[12.5px] text-st-warning"
            :title="`Not saved to the site yet. Kept only in this browser, on this device, ${savedAgo}.`"
          >
            <span class="size-1.5 shrink-0 rounded-full bg-st-warning" />Unsaved
            <span class="hidden 2xl:inline">· kept on this device {{ savedAgo }}</span>
          </span>
        </span>
      </div>

      <!-- A narrow window shuts the list of components -->
      <button
        v-if="ui.previewMode === 'edit' && !componentDrawer"
        ref="addButton"
        type="button"
        class="btn btn-sm"
        @click="openPalette"
      >
        <AppIcon icon="add" size="16" />Add block
      </button>
      <button
        type="button"
        class="btn-icon"
        :disabled="!builder.undoStack.length"
        title="Undo (Ctrl+Z)"
        @click="handleUndo"
      >
        <AppIcon icon="undo" size="20" />
      </button>
      <button
        type="button"
        class="btn-icon"
        :disabled="!builder.redoStack.length"
        title="Redo (Ctrl+Y)"
        @click="handleRedo"
      >
        <AppIcon icon="redo" size="20" />
      </button>
      <span class="bar-line max-[1200px]:hidden" />

      <button
        type="button"
        class="btn btn-sm btn-quiet"
        title="Title, web address, track, difficulty, tags and description"
        @click="showDetails = true"
      >
        Details
      </button>
      <button
        type="button"
        class="btn-icon"
        title="Version history"
        :aria-pressed="showVersions"
        @click="showVersions = !showVersions"
      >
        <AppIcon icon="history" size="20" />
      </button>
      <button type="button" class="btn-icon" title="Asset library" @click="showAssetLibrary = true">
        <AppIcon icon="photo_library_outline" size="20" />
      </button>
      <button
        type="button"
        class="btn btn-sm btn-quiet !px-2"
        :aria-pressed="showFontExplorer"
        :title="
          themeFonts.dropped
            ? 'Font Pairing Explorer: a font of this tutorial is no longer offered'
            : 'Font Pairing Explorer'
        "
        @click="showFontExplorer = !showFontExplorer"
      >
        <AppIcon icon="font_download_outline" size="20" />
        <AppIcon
          v-if="themeFonts.dropped"
          icon="warning_outline"
          size="16"
          class="text-st-warning"
        />
        <span
          v-if="themeFonts.heading || themeFonts.body"
          class="font-mono text-[12px] font-normal max-[1700px]:hidden"
          >{{ themeFonts.heading ?? '—' }} / {{ themeFonts.body ?? '—' }}</span
        >
      </button>
      <span class="bar-line max-[1200px]:hidden" />

      <div class="mode flex rounded-brand bg-b-surface2 p-0.5" role="group" aria-label="View">
        <button
          v-for="(icon, mode) in MODES"
          :key="mode"
          type="button"
          class="flex h-8 cursor-pointer items-center gap-1.5 rounded-chip border border-transparent px-2.5 text-[13px] font-medium capitalize text-b-ink2"
          :title="mode"
          :aria-pressed="ui.previewMode === mode"
          @click="updateDrawerState(mode)"
        >
          <AppIcon :icon="icon" size="18" />
          <span class="max-[1536px]:sr-only">{{ mode }}</span>
        </button>
      </div>
      <input
        :value="builder.pageTree.canvas_max_width ?? ''"
        type="text"
        placeholder="max-width…"
        title="Tutorial canvas max width (e.g. 860px, 70ch)"
        aria-label="Canvas max width"
        class="field field-sm ml-1 !w-24 font-mono max-[1200px]:ml-0"
        @input="builder.setCanvasMaxWidth(($event.target as HTMLInputElement).value)"
      />
      <span class="bar-line max-[1200px]:hidden" />

      <button
        type="button"
        class="btn btn-primary"
        :disabled="builder.isSaving"
        @click="handleSave"
      >
        <AppIcon icon="save_outline" size="17" />Save
      </button>
      <button
        v-if="
          auth.hasRole('author', 'editor', 'admin') && tutorialStore.current?.status === 'draft'
        "
        type="button"
        class="btn ml-1 max-[1200px]:ml-0"
        :disabled="submitting"
        @click="submitForReview"
      >
        Submit for Review
      </button>
      <button
        v-if="tutorialStore.current?.status === 'published'"
        type="button"
        class="btn ml-1 max-[1200px]:ml-0"
        :disabled="isPushingLive"
        :aria-busy="isPushingLive"
        @click="handlePushLive"
      >
        <AppIcon icon="cloud_upload_outline" size="17" />Push to live
      </button>
    </header>

    <p class="sr-only" aria-live="polite">{{ spoken }}</p>

    <!-- Body: palette | canvas | sidebar -->
    <VLayout class="relative flex-1 overflow-hidden">
      <BuilderPalette @add-block="onBlockAdded" />

      <!-- Canvas -->
      <VMain class="min-w-0 flex-1 overflow-y-auto">
        <div class="p-4 page-content" @click.self="ui.selectBlock(null)">
          <PageBlocks
            v-if="ui.previewMode !== 'edit'"
            as="div"
            class="px-4 pb-14 sm:px-6"
            :page-tree="builder.pageTree"
            :theme="tutorialStore.current?.theme"
            tutorial-id=""
            :phone="ui.previewMode === 'mobile' ? PHONE : undefined"
          />
          <div
            v-else
            class="mx-auto tutorial-canvas"
            :style="{
              maxWidth: builder.pageTree.canvas_max_width ?? undefined,
              '--tutorial-heading-font': tutorialStore.current?.theme?.heading_font ?? undefined,
              '--tutorial-body-font': tutorialStore.current?.theme?.body_font ?? undefined,
            }"
            @click.self="ui.selectBlock(null)"
          >
            <!-- Empty state -->
            <div
              v-if="builder.pageTree.layout.length === 0"
              class="rounded-brand border border-dashed border-b-subtle px-6 py-24 text-center font-sans"
            >
              <p class="text-[15px] font-medium text-b-ink">
                Click a component from the left panel to add it
              </p>
              <p class="mt-1 text-[13.5px] text-b-muted">
                Then drag it by its bar, or use the arrows in the bar, to reorder
              </p>
            </div>

            <!-- Block list -->
            <div class="space-y-2">
              <div
                v-for="(block, index) in builder.pageTree.layout"
                :key="block.id"
                class="block-row"
                :class="{
                  'opacity-40': dragIndex === index,
                  'drag-over': dragOverIndex === index && dragIndex !== index,
                  'drag-below': dragIndex !== null && dragIndex < index,
                }"
                draggable="true"
                @dragstart="onDragStart(index)"
                @dragover="onDragOver($event, index)"
                @drop="onDrop($event, index)"
                @dragend="onDragEnd"
                @keydown="onBlockKey($event, block.id)"
              >
                <BuilderBlock
                  :block="block"
                  :selected="ui.selectedId === block.id"
                  :preview="false"
                  :first="index === 0"
                  :last="index === builder.pageTree.layout.length - 1"
                  @move="by => moveBy(block.id, by)"
                  @select="ui.selectBlock(block.id)"
                  @duplicate="builder.duplicateBlock(block.id)"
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
      <BlockDrawer />
    </VLayout>
  </div>

  <BuilderRecoveryModal />

  <FontPairingExplorer v-model="showFontExplorer" />

  <TutorialDetailsPanel v-model="showDetails" />

  <AssetPickerDialog v-model="showAssetLibrary" browse-only />
</template>

<style scoped>
.bar-line {
  flex: none;
  width: 1px;
  height: 24px;
  margin-inline: 6px;
  background: var(--b-border);
}
header [aria-pressed='true'] {
  color: var(--b-ink);
  background: var(--b-surface-2);
}
.mode [aria-pressed='true'] {
  border-color: var(--b-border-2);
  background: var(--b-card);
}

.block-row {
  transition: opacity 0.15s;
}
.block-row.drag-over {
  margin-top: -2px;
  border-top: 2px solid var(--brand-primary);
}
/* A block dragged down lands under the one it is dropped on */
.block-row.drag-over.drag-below {
  margin-top: 0;
  margin-bottom: -2px;
  border-top: 0;
  border-bottom: 2px solid var(--brand-primary);
}
</style>
