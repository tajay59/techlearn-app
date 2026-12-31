import { defineStore } from 'pinia'
import { ref, toRaw } from 'vue'
import api from '@/composables/useApi'
import { useAuthStore } from '@/stores/auth'
import { useBuilderUIStore } from '@/stores/builderUI'
import { idbPersist, idbLoad, idbClear } from '@/composables/useBuilderIDB'
import type { IDBSession } from '@/composables/useBuilderIDB'
import type { PageTree, AnyBlock, BlockStyle } from '@/types/tutorial'
import { copyBlock } from '@/utils/blockCopy'
import { withLook, type BlockLook } from '@/utils/blockLook'
import { migratePageTree } from '@/utils/blockMigrations'
import { objectId } from '@/utils/objectId'
import { SIM_BLOCK_TYPES } from '@/utils/simulation'
import { apiProblem, problemKind } from '@/utils/apiError'

/** A version that was saved after the page in hand was opened. */
export interface NewerVersion {
  id: string
  number: number
  savedAt: string
  savedBy: string
}

export interface LockInfo {
  locked_by: string
  locked_by_id?: string
  since: string
}

// From the raw value: the history is large, and slow to read through Vue.
function deepClone<T>(v: T): T {
  return JSON.parse(JSON.stringify(toRaw(v)))
}

const UNDO_LIMIT = 50
const SNAPSHOT_DEBOUNCE_MS = 600

export const useBuilderStore = defineStore('builder', () => {
  const tutorialId = ref<string | null>(null)
  const pageTree = ref<PageTree>({ schema_version: '1.0', layout: [] })
  const undoStack = ref<PageTree[]>([])
  const redoStack = ref<PageTree[]>([])
  const isDirty = ref(false)
  const isSaving = ref(false)
  const lockInfo = ref<LockInfo | null>(null)
  const lockLost = ref(false)

  // null = never saved locally, number = timestamp of last local write
  const localSavedAt = ref<number | null>(null)
  const notKept = ref(false) // the browser refused to keep a copy
  const saveFailed = ref(false) // the last save; until one succeeds
  // null = unsynced local changes exist, number = timestamp of last server sync
  const syncedAt = ref<number | null>(null)

  // Exposed for recovery prompt
  const pendingRecovery = ref<IDBSession | null>(null)

  // The saved version that the page in hand was made from. The server refuses a
  // save when there is a newer one: it would be replaced without anyone knowing.
  let baseVersionId: string | undefined
  const newerVersion = ref<NewerVersion | null>(null)

  // The builder page sets this while the tutorial opens or someone else holds
  // it. Edits and saves then do nothing: the page tree in hand isn't yet this
  // tutorial's (or isn't ours to change), and a menu that Vuetify moved out of
  // the page, still open, could otherwise call them.
  const inputBlocked = ref(false)
  function setInputBlocked(value: boolean) {
    inputBlocked.value = value
  }

  let heartbeat: { timer?: ReturnType<typeof setTimeout> } | null = null
  let snapshotTimer: ReturnType<typeof setTimeout> | null = null
  let pendingSnapshot: PageTree | null = null

  // Changes to the open tutorial, counted so that a save knows whether there
  // were any while it was under way. Opening a tutorial starts a new count.
  let edits = { count: 0 }
  let savesUnderWay = 0

  function findBlock(blocks: AnyBlock[], id: string): AnyBlock | null {
    for (const b of blocks) {
      if (b.id === id) return b
      if (b.children?.length) {
        const found = findBlock(b.children, id)
        if (found) return found
      }
    }
    return null
  }

  function findParent(blocks: AnyBlock[], id: string): AnyBlock | null {
    for (const b of blocks) {
      if (b.children?.some(c => c.id === id)) return b
      const found = findParent(b.children ?? [], id)
      if (found) return found
    }
    return null
  }

  // Readers sort by display_order, so a new block needs the highest: after
  // blocks were removed, their number is no longer it.
  function nextOrder(blocks: AnyBlock[]): number {
    return Math.max(-1, ...blocks.map(b => b.display_order)) + 1
  }

  const _me = () => useAuthStore().user?.id

  function _persistToIDB() {
    if (!tutorialId.value) return
    const opened = edits
    // This runs at every key press, so the history goes in as it is, read past
    // Vue: its pages are copies already, which nothing changes any more. Copying
    // up to 50 pages again made typing slow.
    const undo = [...toRaw(undoStack.value)]
    // The step of typing under way counts too: recovery can undo it.
    if (pendingSnapshot) undo.push(pendingSnapshot)
    idbPersist(
      tutorialId.value,
      deepClone(pageTree.value),
      undo.slice(-UNDO_LIMIT),
      pendingSnapshot ? [] : [...toRaw(redoStack.value)],
      syncedAt.value,
      baseVersionId,
      _me(),
    ).then(
      () => {
        if (edits !== opened) return
        localSavedAt.value = Date.now()
        notKept.value = false
      },
      () => {
        // The browser's storage is full or switched off: only the page has it
        if (edits === opened) notKept.value = true
      },
    )
  }

  // Every change ends here, after the page tree has it: the local copy is what
  // comes back after a crash.
  function _changed() {
    edits.count++
    isDirty.value = true
    syncedAt.value = null
    _persistToIDB()
  }

  // Another page in place of the one on screen: the settings drawer goes on with
  // the block's new copy, or closes if the block isn't in it.
  function _replaceTree(tree: PageTree) {
    pageTree.value = tree
    useBuilderUIStore().refreshDrawer(id => findBlock(pageTree.value.layout, id))
  }

  function _pushUndo(state: PageTree) {
    undoStack.value.push(state)
    if (undoStack.value.length > UNDO_LIMIT) undoStack.value.shift()
    redoStack.value = []
  }

  // Immediate snapshot — used for structural changes (add, remove, move, toggle)
  function _snapshot() {
    _flushPendingSnapshot() // typing just before it is a step of its own
    _pushUndo(deepClone(pageTree.value))
  }

  // Debounced snapshot — used for prop/style edits so rapid typing coalesces into one entry
  function _snapshotDebounced() {
    if (snapshotTimer) clearTimeout(snapshotTimer)
    else pendingSnapshot = deepClone(pageTree.value)
    snapshotTimer = setTimeout(_flushPendingSnapshot, SNAPSHOT_DEBOUNCE_MS)
  }

  function _dropPendingSnapshot() {
    if (snapshotTimer) clearTimeout(snapshotTimer)
    snapshotTimer = null
    pendingSnapshot = null
  }

  function _flushPendingSnapshot() {
    const state = pendingSnapshot
    _dropPendingSnapshot()
    if (state) _pushUndo(state)
  }

  function undo() {
    if (inputBlocked.value) return
    _flushPendingSnapshot()
    if (!undoStack.value.length) return
    redoStack.value.push(deepClone(pageTree.value))
    _replaceTree(undoStack.value.pop()!)
    _changed()
  }

  function redo() {
    if (inputBlocked.value) return
    _flushPendingSnapshot()
    if (!redoStack.value.length) return
    undoStack.value.push(deepClone(pageTree.value))
    _replaceTree(redoStack.value.pop()!)
    _changed()
  }

  /** At the end of the page, or right after the block `after`. */
  function addBlock(
    type: string,
    props: Record<string, unknown> = {},
    after: string | null = null,
  ): string {
    if (inputBlocked.value) return ''
    _snapshot()
    const block = {
      id: crypto.randomUUID(),
      type,
      grid: { x: 0, y: 0, w: 12, h: 4 },
      display_order: nextOrder(pageTree.value.layout),
      visible: true,
      props: deepClone(props), // the palette passes the same object each time
      children: [],
    } as AnyBlock
    const layout = pageTree.value.layout
    const place = after ? layout.findIndex(b => b.id === after) : -1
    if (place === -1) layout.push(block)
    else {
      layout.splice(place + 1, 0, block)
      layout.forEach((b, i) => (b.display_order = i))
    }
    _changed()
    return block.id
  }

  /** Puts a copy right after a block of the page or of a container. */
  function duplicateBlock(id: string): string {
    if (inputBlocked.value) return ''
    const parent = findParent(pageTree.value.layout, id)
    const blocks = parent ? parent.children! : pageTree.value.layout
    const place = blocks.findIndex(b => b.id === id)
    if (place === -1) return ''
    _snapshot()
    const copy = copyBlock(blocks[place])
    blocks.splice(place + 1, 0, copy)
    blocks.forEach((b, i) => (b.display_order = i))
    const slots: Array<{ blockIds?: string[] }> =
      (parent?.props as any)?.tabs ?? (parent?.props as any)?.items ?? []
    for (const { blockIds } of slots) {
      const at = blockIds?.indexOf(id) ?? -1
      if (at !== -1) blockIds!.splice(at + 1, 0, copy.id)
    }
    _changed()
    useBuilderUIStore().notifyBlockCopied(copy)
    return copy.id
  }

  /** Removes a block of the page, or one inside a container: the settings
   *  drawer deletes either. */
  function removeBlock(id: string) {
    if (inputBlocked.value) return
    const parent = findParent(pageTree.value.layout, id)
    if (parent) return removeChildBlock(parent.id, id)
    const place = pageTree.value.layout.findIndex(b => b.id === id)
    if (place === -1) return
    _snapshot()
    const left = pageTree.value.layout.filter(b => b.id !== id)
    pageTree.value.layout = left
    _changed()
    useBuilderUIStore().notifyBlockRemoved(id, (left[place] ?? left[place - 1])?.id)
  }

  function addChildBlock(
    parentId: string,
    tabId: string,
    type: string,
    defaultProps: Record<string, unknown> = {},
  ): string {
    if (inputBlocked.value) return ''
    const parent = findBlock(pageTree.value.layout, parentId)
    if (!parent) return ''
    _snapshot()
    const id = crypto.randomUUID()
    const child = {
      id,
      type,
      grid: { x: 0, y: 0, w: 12, h: 4 },
      display_order: nextOrder(parent.children ?? []),
      visible: true,
      props: deepClone(defaultProps),
      children: [],
    } as AnyBlock
    if (!parent.children) (parent as any).children = []
    parent.children!.push(child)
    // Support both tabs-style (props.tabs) and accordion-style (props.items) containers
    const containers: Array<{ id: string; blockIds: string[] }> | undefined =
      (parent.props as any).tabs ?? (parent.props as any).items
    if (containers) {
      const slot = containers.find(t => t.id === tabId)
      if (slot) slot.blockIds.push(id)
    }
    _changed()
    return id
  }

  function removeChildBlock(parentId: string, childId: string) {
    if (inputBlocked.value) return
    const parent = findBlock(pageTree.value.layout, parentId)
    if (!parent?.children?.some(c => c.id === childId)) return
    _snapshot()
    parent.children = parent.children.filter(c => c.id !== childId)
    const containers: Array<{ id: string; blockIds: string[] }> | undefined =
      (parent.props as any).tabs ?? (parent.props as any).items
    if (containers)
      containers.forEach(t => {
        t.blockIds = t.blockIds.filter(id => id !== childId)
      })
    _changed()
    useBuilderUIStore().notifyBlockRemoved(childId, parentId)
  }

  function moveBlock(fromIndex: number, toIndex: number) {
    if (inputBlocked.value) return
    _snapshot()
    const layout = [...pageTree.value.layout]
    const [moved] = layout.splice(fromIndex, 1)
    layout.splice(toIndex, 0, moved)
    layout.forEach((b, i) => {
      b.display_order = i
    })
    pageTree.value.layout = layout
    _changed()
  }

  function updateProp(id: string, key: string, value: unknown) {
    if (inputBlocked.value) return
    const block = findBlock(pageTree.value.layout, id)
    if (!block) return
    _snapshotDebounced()
    block.props = { ...block.props, [key]: value }
    _changed()
  }

  function updateStyle(id: string, key: keyof BlockStyle, value: string) {
    if (inputBlocked.value) return
    const block = findBlock(pageTree.value.layout, id)
    if (!block) return
    _snapshotDebounced()
    block.style = { ...(block.style ?? {}), [key]: value !== '' ? value : undefined }
    _changed()
  }

  /** Gives a block another look, in one step for Undo. */
  function setLook(id: string, look: BlockLook) {
    if (inputBlocked.value) return
    const block = findBlock(pageTree.value.layout, id)
    if (!block) return
    _snapshot()
    Object.assign(block, withLook(block, look))
    _changed()
  }

  function updateGrid(id: string, grid: Partial<AnyBlock['grid']>) {
    if (inputBlocked.value) return
    const block = findBlock(pageTree.value.layout, id)
    if (!block) return
    _snapshotDebounced()
    Object.assign(block.grid, grid)
    _changed()
  }

  function setCanvasMaxWidth(value: string) {
    if (inputBlocked.value) return
    _snapshotDebounced()
    pageTree.value.canvas_max_width = value || undefined
    _changed()
  }

  // A simulation block can switch to another simulation type; its settings
  // stay. No other block changes type.
  function setSimulationType(id: string, type: string) {
    if (inputBlocked.value) return
    const isSim = (t: string) => (SIM_BLOCK_TYPES as readonly string[]).includes(t)
    const block = findBlock(pageTree.value.layout, id)
    if (!block || block.type === type || !isSim(type) || !isSim(block.type)) return
    _snapshot()
    ;(block as { type: string }).type = type
    // Older blocks kept the picker's choice in props.type, which nothing reads.
    if ('type' in block.props) {
      const { type: _unused, ...rest } = block.props as Record<string, unknown>
      block.props = rest as AnyBlock['props']
    }
    _changed()
  }

  function toggleVisible(id: string) {
    if (inputBlocked.value) return
    const block = findBlock(pageTree.value.layout, id)
    if (!block) return
    _snapshot()
    block.visible = !block.visible
    _changed()
  }

  async function loadTutorial(id: string) {
    // Every request address in this store is built from tutorialId (TH-65).
    if (!objectId(id)) throw new Error('There is no such tutorial.')
    tutorialId.value = id
    _dropPendingSnapshot()
    edits = { count: 0 }
    undoStack.value = []
    redoStack.value = []
    isDirty.value = false
    syncedAt.value = null
    localSavedAt.value = null
    notKept.value = false
    saveFailed.value = false
    pendingRecovery.value = null
    baseVersionId = 'unknown' // until it is loaded: a save asks first
    newerVersion.value = null

    try {
      const session = await idbLoad(id, _me())
      if (tutorialId.value !== id) return // another tutorial was opened meanwhile
      if (session && session.syncedAt === null) {
        pendingRecovery.value = session
        return
      }
    } catch {
      /* IDB unavailable — fall through to server */
    }

    await _loadFromServer(id)
  }

  // False if the answer came too late: another tutorial was opened meanwhile,
  // or `unwanted` says so.
  async function _loadFromServer(id: string, unwanted = () => false): Promise<boolean> {
    const res = await api.get<PageTree>(`/tutorials/${id}/page-tree`)
    if (tutorialId.value !== id || unwanted()) return false
    baseVersionId = res.headers?.['x-page-version']
    newerVersion.value = null
    _replaceTree(migratePageTree(res.data))
    isDirty.value = false
    syncedAt.value = Date.now()
    localSavedAt.value = Date.now()
    return true
  }

  /** Whether the server has a version that the local copy on offer doesn't know. */
  async function lookForNewer() {
    const session = pendingRecovery.value
    const id = tutorialId.value
    if (!id || !session) return
    let latest: { id: string; version_number: number; created_at: string; created_by: string }
    try {
      const res = await api.get(`/tutorials/${id}/versions`, { params: { per_page: 1 } })
      latest = res.data?.data?.[0]
    } catch {
      return // the save asks the server again
    }
    if (!latest || pendingRecovery.value !== session) return
    const known = session.baseVersionId
    // A copy from before the base was kept: go by the time
    const newer = known ? known !== latest.id : Date.parse(latest.created_at) > session.savedAt
    if (!known) session.baseVersionId = newer ? 'unknown' : latest.id
    if (newer)
      newerVersion.value = {
        id: latest.id,
        number: latest.version_number,
        savedAt: latest.created_at,
        savedBy: latest.created_by,
      }
  }

  async function resumeFromIDB() {
    const session = pendingRecovery.value
    if (!session) return
    baseVersionId = session.baseVersionId
    _replaceTree(migratePageTree(session.pageTree))
    undoStack.value = session.undoStack.map(migratePageTree)
    redoStack.value = session.redoStack.map(migratePageTree)
    localSavedAt.value = session.savedAt
    syncedAt.value = null
    isDirty.value = true
    pendingRecovery.value = null
  }

  /** Loads the saved version, and only then drops the local copy and closes
   *  the recovery prompt, which opens the builder: opened without the saved
   *  version, it would show an empty page that Save could store over it. If
   *  the load fails, this throws and the choice is still open. */
  async function discardIDBAndLoad() {
    const id = tutorialId.value
    const session = pendingRecovery.value
    if (!id || !session) return
    // The author may choose to resume after all while this loads.
    if (!(await _loadFromServer(id, () => pendingRecovery.value !== session))) return
    pendingRecovery.value = null
    try {
      await idbClear(id, _me())
    } catch {
      /* ok */
    }
  }

  // Takes the lock of `id`. False if the builder left that tutorial while the
  // request was under way: then the lock is given back, as nothing else would
  // release it before it expires.
  async function _takeLock(id: string): Promise<boolean> {
    await api.post(`/tutorials/${id}/lock/acquire`)
    if (tutorialId.value === id) return true
    await _giveBackLock(id)
    return false
  }

  // Locks on their way back. Opening the same tutorial again waits for its own:
  // a release that arrives late would give back the new lock.
  const releasing = new Map<string, Promise<void>>()
  const saves = new Map<string, Promise<unknown>>() // the last one under way

  function _giveBackLock(id: string): Promise<void> {
    // After a save under way, which is refused without the lock
    const give = () => api.delete(`/tutorials/${id}/lock/release`)
    const saving = saves.get(id)
    const release = (saving ? saving.then(give, give) : give())
      .then(
        () => {},
        () => {}, // already gone
      )
      .finally(() => {
        if (releasing.get(id) === release) releasing.delete(id)
      })
    releasing.set(id, release)
    return release
  }

  async function acquireLock(): Promise<boolean> {
    const id = tutorialId.value
    if (!id) return false
    try {
      const release = releasing.get(id)
      if (release) {
        await release
        if (tutorialId.value !== id) return false
      }
      if (!(await _takeLock(id))) return false
      _startHeartbeat(id)
      return true
    } catch (err: any) {
      if (tutorialId.value !== id) return false
      if (problemKind(err) === 'tutorial-locked') {
        const holder = err.response.data
        const auth = useAuthStore()
        if (holder.locked_by_id && auth.user && holder.locked_by_id === auth.user.id) {
          try {
            await api.delete(`/tutorials/${id}/lock/release`)
            if (!(await _takeLock(id))) return false
            _startHeartbeat(id)
            return true
          } catch {
            if (tutorialId.value !== id) return false
          }
        }
        lockInfo.value = holder
      }
      return false
    }
  }

  async function releaseLock() {
    if (!tutorialId.value) return
    _stopHeartbeat()
    await _giveBackLock(tutorialId.value)
  }

  // The server keeps a lock for 10 minutes. A renewal that fails is tried again
  // soon: a short loss of connection is no reason to stop the author.
  const RENEW = 5 * 60 * 1000
  const RETRY = 30 * 1000

  function _startHeartbeat(id: string) {
    _stopHeartbeat()
    const mine: typeof heartbeat = {}
    heartbeat = mine
    const beat = async () => {
      const lock = await _renewLock(id, () => heartbeat !== mine)
      // Released meanwhile: the author left, and doesn't want it back
      if (heartbeat !== mine) return
      if (lock === 'lost') {
        _stopHeartbeat()
        lockLost.value = true
      } else mine.timer = setTimeout(beat, lock === 'kept' ? RENEW : RETRY)
    }
    mine.timer = setTimeout(beat, RENEW)
  }

  /** `lost` only if the server says that it isn't the author's any more. */
  async function _renewLock(id: string, left: () => boolean): Promise<'kept' | 'later' | 'lost'> {
    try {
      await api.put(`/tutorials/${id}/lock/heartbeat`)
      return 'kept'
    } catch (err: any) {
      if (err?.response?.status === 403) return 'lost'
      if (err?.response?.status !== 404 || left()) return 'later'
    }
    try {
      return (await _takeLock(id)) ? 'kept' : 'later' // it had run out
    } catch (err: any) {
      if (problemKind(err) === 'tutorial-locked')
        return err.response.data.locked_by_id === useAuthStore().user?.id ? 'kept' : 'lost'
      return [403, 404].includes(err?.response?.status) ? 'lost' : 'later'
    }
  }

  function _stopHeartbeat() {
    clearTimeout(heartbeat?.timer)
    heartbeat = null
  }

  /** Sends the page. If the lock is gone, as when another window of the author's
   *  gave it back, it is taken again: the base version tells whether anybody
   *  saved meanwhile. */
  async function _send(id: string, body: object) {
    const put = () => api.put<{ version_id?: string }>(`/tutorials/${id}/page-tree`, body)
    try {
      return await put()
    } catch (err) {
      if (problemKind(err) !== 'lock-needed') throw err
      const taken = await _takeLock(id).catch(why => {
        throw problemKind(why) === 'tutorial-locked' ? why : err // who has it
      })
      if (!taken) throw err
      return await put()
    }
  }

  /** Saves a new version and returns its id. Refused, with `newerVersion` set, if
   *  there is a newer one than the page was made from; `over` puts it on top. */
  async function saveManual(label?: string, over = false): Promise<string | undefined> {
    const id = tutorialId.value
    if (!id || inputBlocked.value) return undefined
    _flushPendingSnapshot() // typing after the save is a new step
    const opened = edits
    const sent = opened.count
    savesUnderWay++
    isSaving.value = true
    if (over && newerVersion.value) baseVersionId = newerVersion.value.id
    newerVersion.value = null
    const sending = _send(id, {
      ...pageTree.value,
      _save_type: 'manual',
      _label: label ?? null,
      _base_version_id: baseVersionId,
    })
    saves.set(id, sending)
    try {
      const res = await sending
      if (edits === opened) {
        baseVersionId = res.data?.version_id
        saveFailed.value = false
      }
      // What was changed while this saved is still unsaved, here and in the
      // local copy.
      if (opened.count === sent) {
        try {
          await idbClear(id, _me()) // the server has it: nothing to offer any more
        } catch {
          /* IDB unavailable — the server has the page */
        }
      }
      // If another tutorial was opened while this one saved, its state stays as it is.
      if (edits === opened && opened.count === sent) {
        isDirty.value = false
        syncedAt.value = Date.now()
      } else if (edits === opened) _persistToIDB() // made from the new version now
      return res.data?.version_id
    } catch (err) {
      if (edits === opened) saveFailed.value = true
      const newer = problemKind(err) === 'edited-meanwhile' ? apiProblem(err) : undefined
      if (newer?.version_id && edits === opened)
        newerVersion.value = {
          id: newer.version_id as string,
          number: newer.version_number as number,
          savedAt: newer.saved_at as string,
          savedBy: newer.saved_by as string,
        }
      throw err
    } finally {
      if (saves.get(id) === sending) saves.delete(id)
      savesUnderWay--
      isSaving.value = savesUnderWay > 0
    }
  }

  function reset() {
    _stopHeartbeat()
    _dropPendingSnapshot()
    edits = { count: 0 }
    tutorialId.value = null
    pageTree.value = { schema_version: '1.0', layout: [] }
    undoStack.value = []
    redoStack.value = []
    isDirty.value = false
    isSaving.value = false
    lockInfo.value = null
    lockLost.value = false
    localSavedAt.value = null
    notKept.value = false
    saveFailed.value = false
    syncedAt.value = null
    pendingRecovery.value = null
    baseVersionId = undefined
    newerVersion.value = null
    useBuilderUIStore().reset()
  }

  /** A block of the open page, nested ones too. */
  const blockById = (id: string) => findBlock(pageTree.value.layout, id)

  return {
    blockById,
    tutorialId,
    pageTree,
    undoStack,
    redoStack,
    isDirty,
    isSaving,
    lockInfo,
    lockLost,
    localSavedAt,
    notKept,
    saveFailed,
    syncedAt,
    pendingRecovery,
    newerVersion,
    lookForNewer,
    inputBlocked,
    setInputBlocked,
    undo,
    redo,
    addBlock,
    duplicateBlock,
    removeBlock,
    addChildBlock,
    removeChildBlock,
    moveBlock,
    updateProp,
    updateStyle,
    setLook,
    updateGrid,
    setCanvasMaxWidth,
    setSimulationType,
    toggleVisible,
    loadTutorial,
    resumeFromIDB,
    discardIDBAndLoad,
    acquireLock,
    releaseLock,
    saveManual,
    reset,
  }
})
