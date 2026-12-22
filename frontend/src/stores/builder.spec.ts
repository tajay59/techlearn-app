import { flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import api from '@/composables/useApi'
import { idbClear, idbLoad } from '@/composables/useBuilderIDB'
import type { PageTree } from '@/types/tutorial'
import { useBuilderStore } from './builder'

const ID = '6b286584829f5dcccca615fe'
const HEARTBEAT = 5 * 60 * 1000
const onServer = (): PageTree => ({ schema_version: '1.8', layout: [] })

type Store = ReturnType<typeof useBuilderStore>
const types = (store: Store) => store.pageTree.layout.map(b => b.type)

// The store writes to IndexedDB without waiting; let the write finish.
const localCopy = (check: (session: Awaited<ReturnType<typeof idbLoad>>) => void) =>
  vi.waitFor(async () => check(await idbLoad(ID)), { timeout: 3000 })

const typed = (text: string) =>
  localCopy(s => expect(s?.pageTree.layout[0]?.props).toEqual({ text }))

async function open(): Promise<Store> {
  const store = useBuilderStore()
  await store.loadTutorial(ID)
  return store
}

beforeEach(async () => {
  setActivePinia(createPinia())
  await idbClear(ID)
  vi.spyOn(api, 'get').mockImplementation(async () => ({ data: onServer() }))
})
afterEach(() => {
  useBuilderStore().reset()
  vi.useRealTimers()
})

describe('undo and redo', () => {
  it('steps back and forward through added blocks', async () => {
    const store = await open()
    store.addBlock('heading')
    store.addBlock('paragraph')
    store.undo()
    expect(types(store)).toEqual(['heading'])
    store.undo()
    store.undo() // nothing left
    expect(types(store)).toEqual([])
    store.redo()
    store.redo()
    store.redo() // nothing left
    expect(types(store)).toEqual(['heading', 'paragraph'])
  })

  it('drops the redo steps once something new is done', async () => {
    const store = await open()
    store.addBlock('heading')
    store.undo()
    store.addBlock('callout')
    store.redo()
    expect(types(store)).toEqual(['callout'])
  })

  it('takes quick typing as one step', async () => {
    const store = await open()
    const id = store.addBlock('paragraph', { text: '' })
    for (const text of ['O', 'Oh', 'Ohm']) store.updateProp(id, 'text', text)
    store.undo()
    expect(store.pageTree.layout[0].props).toEqual({ text: '' })
    store.redo()
    expect(store.pageTree.layout[0].props).toEqual({ text: 'Ohm' })
  })

  it('keeps the last 50 steps', async () => {
    const store = await open()
    for (let i = 0; i < 55; i++) store.addBlock('divider')
    expect(store.undoStack).toHaveLength(50)
  })
})

describe('unsaved work', () => {
  it('is kept on the device and offered after a crash', async () => {
    const store = await open()
    store.updateProp(store.addBlock('heading', { text: '' }), 'text', 'Not saved')
    await typed('Not saved')

    setActivePinia(createPinia()) // the tab crashed; the page opens again
    const again = await open()
    expect(again.pendingRecovery).not.toBeNull()
    expect(types(again)).toEqual([])

    await again.resumeFromIDB()
    expect(again.pageTree.layout[0].props).toEqual({ text: 'Not saved' })
    expect(again.isDirty).toBe(true)
    again.undo()
    expect(again.pageTree.layout[0].props).toEqual({ text: '' })
  })

  // Known bug: the local copy is written before the block is added, so the last
  // block added, removed or moved is missing from it until the next change.
  // Once fixed, this fails: change it.fails to it.
  it.fails('includes a block that was only just added', async () => {
    const store = await open()
    store.addBlock('heading')
    await localCopy(s => expect(s?.pageTree.layout).toHaveLength(1))
  })

  it('can be thrown away for the saved version', async () => {
    const store = await open()
    store.updateProp(store.addBlock('heading'), 'text', 'Not saved')
    await typed('Not saved')
    setActivePinia(createPinia())
    const again = await open()
    await again.discardIDBAndLoad()
    expect(again.pendingRecovery).toBeNull()
    expect(again.isDirty).toBe(false)
    expect(await idbLoad(ID)).toBeNull()
  })

  it('is no longer offered once saved', async () => {
    const put = vi.spyOn(api, 'put').mockResolvedValue({ data: { version_id: 'v2' } })
    const store = await open()
    store.updateProp(store.addBlock('heading'), 'text', 'Not saved')
    await typed('Not saved')
    expect(await store.saveManual('Draft 2')).toBe('v2')
    expect(put).toHaveBeenCalledWith(
      `/tutorials/${ID}/page-tree`,
      expect.objectContaining({ _save_type: 'manual', _label: 'Draft 2' }),
    )
    expect(store.isDirty).toBe(false)

    setActivePinia(createPinia())
    expect((await open()).pendingRecovery).toBeNull()
  })

  it('stays unsaved when the save fails', async () => {
    vi.spyOn(api, 'put').mockRejectedValue(new Error('offline'))
    const store = await open()
    store.addBlock('heading')
    await expect(store.saveManual()).rejects.toThrow('offline')
    expect(store.isDirty).toBe(true)
    expect(store.isSaving).toBe(false)
  })
})

describe('the editing lock', () => {
  const held = {
    response: {
      status: 423,
      data: { detail: { locked_by: 'Ann', locked_by_id: 'u2', since: '' } },
    },
  }

  it('says who holds it when it is taken', async () => {
    vi.spyOn(api, 'post').mockRejectedValue(held)
    const store = await open()
    expect(await store.acquireLock()).toBe(false)
    expect(store.lockInfo).toMatchObject({ locked_by: 'Ann' })
  })

  it('sends a heartbeat every five minutes until it is released', async () => {
    vi.spyOn(api, 'post').mockResolvedValue({ data: {} })
    vi.spyOn(api, 'delete').mockResolvedValue({ data: {} })
    const put = vi.spyOn(api, 'put').mockResolvedValue({ data: {} })
    const store = await open()
    vi.useFakeTimers()
    expect(await store.acquireLock()).toBe(true)
    await vi.advanceTimersByTimeAsync(2 * HEARTBEAT)
    expect(put).toHaveBeenCalledTimes(2)
    await store.releaseLock()
    await vi.advanceTimersByTimeAsync(2 * HEARTBEAT)
    expect(put).toHaveBeenCalledTimes(2)
  })

  it('is taken again if it expired, and reported lost if someone else has it', async () => {
    const post = vi.spyOn(api, 'post').mockResolvedValue({ data: {} })
    vi.spyOn(api, 'put').mockRejectedValue(new Error('expired'))
    const store = await open()
    vi.useFakeTimers()
    await store.acquireLock()
    await vi.advanceTimersByTimeAsync(HEARTBEAT)
    expect(post).toHaveBeenCalledTimes(2)
    expect(store.lockLost).toBe(false)

    post.mockRejectedValue(held)
    await vi.advanceTimersByTimeAsync(HEARTBEAT)
    await flushPromises()
    expect(store.lockLost).toBe(true)
  })
})

describe('the tutorial ID', () => {
  it.each(['../6b286584829f5dcccca615fe/approve', '6b286584829f5dcccca615fe%2F..', 'new', ''])(
    'refuses %j and sends nothing',
    async id => {
      const store = useBuilderStore()
      await expect(store.loadTutorial(id)).rejects.toThrow('There is no such tutorial.')
      expect(api.get).not.toHaveBeenCalled()
      expect(store.tutorialId).toBeNull()
    },
  )
})

describe('while the builder takes no input', () => {
  it('changes nothing and saves nothing, until it takes input again', async () => {
    const store = await open()
    store.addBlock('tabs')
    const before = JSON.stringify(store.pageTree)
    const put = vi.spyOn(api, 'put').mockResolvedValue({ data: {} })
    const id = store.pageTree.layout[0]!.id

    store.setInputBlocked(true)
    store.addBlock('paragraph')
    expect(store.addChildBlock(id, 'tab-1', 'paragraph')).toBe('')
    store.updateProp(id, 'text', 'Changed')
    store.updateStyle(id, 'color', 'red')
    store.updateGrid(id, { w: 6 })
    store.setCanvasMaxWidth('800px')
    store.setSimulationType(id, 'wokwi')
    store.toggleVisible(id)
    store.moveBlock(0, 0)
    store.removeBlock(id)
    store.undo()
    store.redo()
    expect(await store.saveManual()).toBeUndefined()

    expect(JSON.stringify(store.pageTree)).toBe(before)
    expect(put).not.toHaveBeenCalled()

    store.setInputBlocked(false)
    store.addBlock('paragraph')
    expect(types(store)).toEqual(['tabs', 'paragraph'])
  })
})
