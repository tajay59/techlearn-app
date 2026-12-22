import { defineStore } from 'pinia'
import { ref } from 'vue'
import api from '@/composables/useApi'
import { useAuthStore } from '@/stores/auth'
import { useBuilderUIStore } from '@/stores/builderUI'
import { idbPersist, idbLoad, idbMarkSynced, idbClear } from '@/composables/useBuilderIDB'
import type { IDBSession } from '@/composables/useBuilderIDB'
import type { PageTree, AnyBlock, BlockStyle } from '@/types/tutorial'
import { migratePageTree } from '@/utils/blockMigrations'
import { objectId } from '@/utils/objectId'
import { SIM_BLOCK_TYPES } from '@/utils/simulation'

export interface LockInfo {
  locked_by: string
  locked_by_id?: string
  since: string
}

function deepClone<T>(v: T): T {
  return JSON.parse(JSON.stringify(v))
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
  // null = unsynced local changes exist, number = timestamp of last server sync
  const syncedAt = ref<number | null>(null)

  // Exposed for recovery prompt
  const pendingRecovery = ref<IDBSession | null>(null)

  // The builder page sets this while the tutorial opens or someone else holds
  // it. Edits and saves then do nothing: the page tree in hand isn't yet this
  // tutorial's (or isn't ours to change), and a menu that Vuetify moved out of
  // the page, still open, could otherwise call them.
  const inputBlocked = ref(false)
  function setInputBlocked(value: boolean) {
    inputBlocked.value = value
  }

  let heartbeatInterval: ReturnType<typeof setInterval> | null = null
  let snapshotTimer: ReturnType<typeof setTimeout> | null = null
  let pendingSnapshot: PageTree | null = null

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

  function _persistToIDB() {
    if (!tutorialId.value) return
    localSavedAt.value = Date.now()
    idbPersist(
      tutorialId.value,
      deepClone(pageTree.value),
      deepClone(undoStack.value),
      deepClone(redoStack.value),
      syncedAt.value,
    ).catch(() => {
      /* IDB unavailable — not fatal */
    })
  }

  function _commitSnapshot(state: PageTree) {
    undoStack.value.push(state)
    if (undoStack.value.length > UNDO_LIMIT) undoStack.value.shift()
    redoStack.value = []
    isDirty.value = true
    syncedAt.value = null
    _persistToIDB()
  }

  // Immediate snapshot — used for structural changes (add, remove, move, toggle)
  function _snapshot() {
    if (snapshotTimer) {
      clearTimeout(snapshotTimer)
      snapshotTimer = null
      pendingSnapshot = null
    }
    _commitSnapshot(deepClone(pageTree.value))
  }

  // Debounced snapshot — used for prop/style edits so rapid typing coalesces into one entry
  function _snapshotDebounced() {
    if (!snapshotTimer) {
      pendingSnapshot = deepClone(pageTree.value)
    }
    if (snapshotTimer) clearTimeout(snapshotTimer)
    snapshotTimer = setTimeout(() => {
      if (pendingSnapshot) _commitSnapshot(pendingSnapshot)
      snapshotTimer = null
      pendingSnapshot = null
    }, SNAPSHOT_DEBOUNCE_MS)
    isDirty.value = true
    syncedAt.value = null
    _persistToIDB()
  }

  function _flushPendingSnapshot() {
    if (snapshotTimer) {
      clearTimeout(snapshotTimer)
      snapshotTimer = null
      if (pendingSnapshot) _commitSnapshot(pendingSnapshot)
      pendingSnapshot = null
    }
  }

  function undo() {
    if (inputBlocked.value) return
    _flushPendingSnapshot()
    if (!undoStack.value.length) return
    redoStack.value.push(deepClone(pageTree.value))
    pageTree.value = undoStack.value.pop()!
    isDirty.value = true
    syncedAt.value = null
    _persistToIDB()
  }

  function redo() {
    if (inputBlocked.value) return
    _flushPendingSnapshot()
    if (!redoStack.value.length) return
    undoStack.value.push(deepClone(pageTree.value))
    pageTree.value = redoStack.value.pop()!
    isDirty.value = true
    syncedAt.value = null
    _persistToIDB()
  }

  function addBlock(type: string, props: Record<string, unknown> = {}) {
    if (inputBlocked.value) return ''
    _snapshot()
    const block = {
      id: crypto.randomUUID(),
      type,
      grid: { x: 0, y: 0, w: 12, h: 4 },
      display_order: pageTree.value.layout.length,
      visible: true,
      props,
      children: [],
    } as AnyBlock
    pageTree.value.layout.push(block)
    return block.id
  }

  function removeBlock(id: string) {
    if (inputBlocked.value) return
    _snapshot()
    pageTree.value.layout = pageTree.value.layout.filter(b => b.id !== id)
    useBuilderUIStore().notifyBlockRemoved(id)
  }

  function addChildBlock(
    parentId: string,
    tabId: string,
    type: string,
    defaultProps: Record<string, unknown> = {},
  ): string {
    if (inputBlocked.value) return ''
    _snapshot()
    const parent = findBlock(pageTree.value.layout, parentId)
    if (!parent) return ''
    const id = crypto.randomUUID()
    const child = {
      id,
      type,
      grid: { x: 0, y: 0, w: 12, h: 4 },
      display_order: parent.children?.length ?? 0,
      visible: true,
      props: defaultProps,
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
    return id
  }

  function removeChildBlock(parentId: string, childId: string) {
    if (inputBlocked.value) return
    _snapshot()
    const parent = findBlock(pageTree.value.layout, parentId)
    if (!parent || !parent.children) return
    parent.children = parent.children.filter(c => c.id !== childId)
    const containers: Array<{ id: string; blockIds: string[] }> | undefined =
      (parent.props as any).tabs ?? (parent.props as any).items
    if (containers)
      containers.forEach(t => {
        t.blockIds = t.blockIds.filter(id => id !== childId)
      })
    useBuilderUIStore().notifyBlockRemoved(childId)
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
  }

  function updateProp(id: string, key: string, value: unknown) {
    if (inputBlocked.value) return
    const block = findBlock(pageTree.value.layout, id)
    if (!block) return
    _snapshotDebounced()
    block.props = { ...block.props, [key]: value }
  }

  function updateStyle(id: string, key: keyof BlockStyle, value: string) {
    if (inputBlocked.value) return
    const block = findBlock(pageTree.value.layout, id)
    if (!block) return
    _snapshotDebounced()
    block.style = { ...(block.style ?? {}), [key]: value !== '' ? value : undefined }
  }

  function updateGrid(id: string, grid: Partial<AnyBlock['grid']>) {
    if (inputBlocked.value) return
    const block = findBlock(pageTree.value.layout, id)
    if (!block) return
    Object.assign(block.grid, grid)
    isDirty.value = true
    syncedAt.value = null
    _persistToIDB()
  }

  function setCanvasMaxWidth(value: string) {
    if (inputBlocked.value) return
    pageTree.value.canvas_max_width = value || undefined
    isDirty.value = true
    syncedAt.value = null
    _persistToIDB()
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
    _persistToIDB()
  }

  function toggleVisible(id: string) {
    if (inputBlocked.value) return
    const block = findBlock(pageTree.value.layout, id)
    if (!block) return
    _snapshot()
    block.visible = !block.visible
  }

  async function loadTutorial(id: string) {
    // Every request address in this store is built from tutorialId (TH-65).
    if (!objectId(id)) throw new Error('There is no such tutorial.')
    tutorialId.value = id
    undoStack.value = []
    redoStack.value = []
    isDirty.value = false
    syncedAt.value = null
    localSavedAt.value = null
    pendingRecovery.value = null

    try {
      const session = await idbLoad(id)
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

  async function _loadFromServer(id: string) {
    const res = await api.get<PageTree>(`/tutorials/${id}/page-tree`)
    if (tutorialId.value !== id) return // another tutorial was opened meanwhile
    pageTree.value = migratePageTree(res.data)
    isDirty.value = false
    syncedAt.value = Date.now()
    localSavedAt.value = Date.now()
  }

  async function resumeFromIDB() {
    const session = pendingRecovery.value
    if (!session) return
    pageTree.value = migratePageTree(session.pageTree)
    undoStack.value = session.undoStack
    redoStack.value = session.redoStack
    localSavedAt.value = session.savedAt
    syncedAt.value = null
    isDirty.value = true
    pendingRecovery.value = null
  }

  async function discardIDBAndLoad() {
    const id = tutorialId.value
    if (!id) return
    pendingRecovery.value = null
    try {
      await idbClear(id)
    } catch {
      /* ok */
    }
    await _loadFromServer(id)
  }

  async function acquireLock(): Promise<boolean> {
    if (!tutorialId.value) return false
    try {
      await api.post(`/tutorials/${tutorialId.value}/lock/acquire`)
      _startHeartbeat()
      return true
    } catch (err: any) {
      if (err.response?.status === 423) {
        const detail = err.response.data.detail
        const auth = useAuthStore()
        if (detail?.locked_by_id && auth.user && detail.locked_by_id === auth.user.id) {
          try {
            await api.delete(`/tutorials/${tutorialId.value}/lock/release`)
            await api.post(`/tutorials/${tutorialId.value}/lock/acquire`)
            _startHeartbeat()
            return true
          } catch {
            /* fall through */
          }
        }
        lockInfo.value = detail
      }
      return false
    }
  }

  async function releaseLock() {
    if (!tutorialId.value) return
    _stopHeartbeat()
    try {
      await api.delete(`/tutorials/${tutorialId.value}/lock/release`)
    } catch {
      /* already gone */
    }
  }

  function _startHeartbeat() {
    _stopHeartbeat()
    heartbeatInterval = setInterval(
      async () => {
        if (!tutorialId.value) return
        try {
          await api.put(`/tutorials/${tutorialId.value}/lock/heartbeat`)
        } catch {
          // Lock expired or evicted — attempt silent re-acquire once
          try {
            await api.post(`/tutorials/${tutorialId.value}/lock/acquire`)
            // Re-acquired successfully; continue editing
          } catch {
            // Another user holds it or server error — stop editing
            _stopHeartbeat()
            lockLost.value = true
          }
        }
      },
      5 * 60 * 1000,
    )
  }

  function _stopHeartbeat() {
    if (heartbeatInterval) {
      clearInterval(heartbeatInterval)
      heartbeatInterval = null
    }
  }

  /** Saves a new version and returns its id. */
  async function saveManual(label?: string): Promise<string | undefined> {
    const id = tutorialId.value
    if (!id || inputBlocked.value) return undefined
    isSaving.value = true
    try {
      const res = await api.put<{ version_id?: string }>(`/tutorials/${id}/page-tree`, {
        ...pageTree.value,
        _save_type: 'manual',
        _label: label ?? null,
      })
      await idbMarkSynced(id)
      // If another tutorial was opened while this one saved, its state stays as it is.
      if (tutorialId.value === id) {
        isDirty.value = false
        syncedAt.value = Date.now()
      }
      return res.data?.version_id
    } finally {
      isSaving.value = false
    }
  }

  function reset() {
    _stopHeartbeat()
    if (snapshotTimer) {
      clearTimeout(snapshotTimer)
      snapshotTimer = null
      pendingSnapshot = null
    }
    tutorialId.value = null
    pageTree.value = { schema_version: '1.0', layout: [] }
    undoStack.value = []
    redoStack.value = []
    isDirty.value = false
    isSaving.value = false
    lockInfo.value = null
    lockLost.value = false
    localSavedAt.value = null
    syncedAt.value = null
    pendingRecovery.value = null
    useBuilderUIStore().reset()
  }

  return {
    tutorialId,
    pageTree,
    undoStack,
    redoStack,
    isDirty,
    isSaving,
    lockInfo,
    lockLost,
    localSavedAt,
    syncedAt,
    pendingRecovery,
    inputBlocked,
    setInputBlocked,
    undo,
    redo,
    addBlock,
    removeBlock,
    addChildBlock,
    removeChildBlock,
    moveBlock,
    updateProp,
    updateStyle,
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
