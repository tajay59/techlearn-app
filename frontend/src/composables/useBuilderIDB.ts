import type { PageTree } from '@/types/tutorial'

const DB_NAME = 'builder_idb'
const DB_VERSION = 1
const STORE = 'builder_sessions'

export interface IDBSession {
  tutorialId: string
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

export async function idbPersist(
  tutorialId: string,
  pageTree: PageTree,
  undoStack: PageTree[],
  redoStack: PageTree[],
  syncedAt: number | null,
  baseVersionId?: string,
): Promise<void> {
  const store = await tx('readwrite')
  const session: IDBSession = {
    tutorialId,
    pageTree,
    undoStack,
    redoStack,
    savedAt: Date.now(),
    syncedAt,
    baseVersionId,
  }
  await idbReq(store.put(session))
}

export async function idbLoad(tutorialId: string): Promise<IDBSession | null> {
  const store = await tx('readonly')
  const result = await idbReq<IDBSession | undefined>(store.get(tutorialId))
  return result ?? null
}

export async function idbMarkSynced(tutorialId: string): Promise<void> {
  const store = await tx('readwrite')
  const session = await idbReq<IDBSession | undefined>(store.get(tutorialId))
  if (!session) return
  await idbReq(store.put({ ...session, syncedAt: Date.now() }))
}

export async function idbClear(tutorialId: string): Promise<void> {
  const store = await tx('readwrite')
  await idbReq(store.delete(tutorialId))
}
