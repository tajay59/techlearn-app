import type { PageTree } from '@/types/tutorial'

const DB_NAME = 'builder_idb'
const DB_VERSION = 1
const STORE = 'builder_sessions'

export interface IDBSession {
  tutorialId: string // the key: see `keyOf`
  pageTree: PageTree
  undoStack: PageTree[]
  redoStack: PageTree[]
  savedAt: number // last local write timestamp
  syncedAt: number | null // null = local changes not yet pushed to server
  baseVersionId?: string // the saved version it was made from; not in older copies
}

let _db: IDBDatabase | null = null

function openDB(): Promise<IDBDatabase> {
  if (_db) return Promise.resolve(_db)
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, DB_VERSION)
    req.onupgradeneeded = () => {
      req.result.createObjectStore(STORE, { keyPath: 'tutorialId' })
    }
    req.onsuccess = () => {
      _db = req.result
      resolve(_db)
    }
    req.onerror = () => reject(req.error)
  })
}

async function tx(mode: IDBTransactionMode): Promise<IDBObjectStore> {
  const db = await openDB()
  return db.transaction(STORE, mode).objectStore(STORE)
}

function idbReq<T>(req: IDBRequest<T>): Promise<T> {
  return new Promise((resolve, reject) => {
    req.onsuccess = () => resolve(req.result)
    req.onerror = () => reject(req.error)
  })
}

// Each person has copies of their own: a browser may be shared. Older copies
// don't say whose they are, and have the tutorial's ID alone.
const keyOf = (tutorialId: string, userId?: string) =>
  userId ? `${userId}:${tutorialId}` : tutorialId

export async function idbPersist(
  tutorialId: string,
  pageTree: PageTree,
  undoStack: PageTree[],
  redoStack: PageTree[],
  syncedAt: number | null,
  baseVersionId?: string,
  userId?: string,
): Promise<void> {
  const store = await tx('readwrite')
  const session: IDBSession = {
    tutorialId: keyOf(tutorialId, userId),
    pageTree,
    undoStack,
    redoStack,
    savedAt: Date.now(),
    syncedAt,
    baseVersionId,
  }
  await idbReq(store.put(session))
}

export async function idbLoad(tutorialId: string, userId?: string): Promise<IDBSession | null> {
  const store = await tx('readonly')
  const own = await idbReq<IDBSession | undefined>(store.get(keyOf(tutorialId, userId)))
  return own ?? (await idbReq<IDBSession | undefined>(store.get(tutorialId))) ?? null
}

export async function idbClear(tutorialId: string, userId?: string): Promise<void> {
  const store = await tx('readwrite')
  await Promise.all([
    idbReq(store.delete(keyOf(tutorialId, userId))),
    idbReq(store.delete(tutorialId)),
  ])
}

/** Copies of pages that the server has, which older versions of the builder
 *  left behind. Unsaved work stays: it is offered to its author again. */
export async function idbForgetSaved(): Promise<void> {
  const store = await tx('readwrite')
  const all = await idbReq<IDBSession[]>(store.getAll())
  await Promise.all(
    all.filter(s => s.syncedAt !== null).map(s => idbReq(store.delete(s.tutorialId))),
  )
}
