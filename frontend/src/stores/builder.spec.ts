import { flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import api from '@/composables/useApi'
import { idbClear, idbForgetSaved, idbLoad, idbPersist } from '@/composables/useBuilderIDB'
import type { AnyBlock, PageTree } from '@/types/tutorial'
import type { User } from '@/types/user'
import { useAuthStore } from './auth'
import { useBuilderStore } from './builder'
import { useBuilderUIStore } from './builderUI'

const ID = '6b286584829f5dcccca615fe'
const OTHER = '6b286584829f5dcccca615ff'
const HEARTBEAT = 5 * 60 * 1000
const TYPING_PAUSE = 600
const onServer = (): PageTree => ({ schema_version: '1.8', layout: [] })

type Store = ReturnType<typeof useBuilderStore>
const types = (store: Store) => store.pageTree.layout.map(b => b.type)
const ids = (blocks: AnyBlock[]) => blocks.map(b => b.id)
const propsOf = (block: AnyBlock) => block.props as Record<string, any>

// The store writes to IndexedDB without waiting; let the write finish.
const localCopy = (check: (session: Awaited<ReturnType<typeof idbLoad>>) => void) =>
  vi.waitFor(async () => check(await idbLoad(ID)), { timeout: 3000 })

const typed = (text: string) =>
  localCopy(s => expect(s?.pageTree.layout[0]?.props).toEqual({ text }))

async function open(id = ID): Promise<Store> {
  const store = useBuilderStore()
  await store.loadTutorial(id)
  return store
}

/** The tab crashed; the page opens again. */
async function reopen(): Promise<Store> {
  setActivePinia(createPinia())
  return open()
}

const spyOn = (method: 'put' | 'post' | 'delete') => vi.spyOn(api, method)
type Spy = ReturnType<typeof spyOn>

/** An answer of the server that comes when the test says so. */
function answerLater<T = unknown>() {
  let arrive!: (value: T) => void
  let fail!: (reason: unknown) => void
  const promise = new Promise<T>((resolve, reject) => {
    arrive = resolve
    fail = reject
  })
  return { promise, arrive, fail }
}

const refused = (status: number, kind: string, detail: string, more = {}) => ({
  response: {
    status,
    data: { type: `https://example.org/problems/${kind}`, status, detail, ...more },
  },
})

// Only the store's own timers: IndexedDB needs setImmediate.
const fakeTimers = () =>
  vi.useFakeTimers({
    toFake: ['setTimeout', 'clearTimeout', 'setInterval', 'clearInterval', 'Date'],
  })

/** A browser that keeps nothing: private mode, a full disk. */
const noStorage = () =>
  vi.spyOn(IDBDatabase.prototype, 'transaction').mockImplementation(() => {
    throw new Error('no storage')
  })

beforeEach(async () => {
  setActivePinia(createPinia())
  await idbClear(ID)
  await idbClear(OTHER)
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

  it('starts a new step after a pause in the typing', async () => {
    const store = await open()
    const id = store.addBlock('paragraph', { text: '' })
    fakeTimers()
    store.updateProp(id, 'text', 'Oh')
    vi.advanceTimersByTime(TYPING_PAUSE - 1)
    store.updateProp(id, 'text', 'Ohm') // still the same step
    vi.advanceTimersByTime(TYPING_PAUSE)
    store.updateProp(id, 'text', 'Ohm and Volt')
    vi.advanceTimersByTime(TYPING_PAUSE)

    store.undo()
    expect(propsOf(store.pageTree.layout[0]).text).toBe('Ohm')
    store.undo()
    expect(propsOf(store.pageTree.layout[0]).text).toBe('')
  })

  it('keeps typing apart from a change made straight after it', async () => {
    const store = await open()
    const id = store.addBlock('paragraph', { text: '' })
    store.updateProp(id, 'text', 'Ohm')
    store.addBlock('divider')
    store.undo()
    expect(store.pageTree.layout.map(b => b.props)).toEqual([{ text: 'Ohm' }])
    store.undo()
    expect(store.pageTree.layout.map(b => b.props)).toEqual([{ text: '' }])
  })

  it('can undo again what was redone', async () => {
    const store = await open()
    store.addBlock('heading')
    store.undo()
    store.redo()
    store.undo()
    expect(types(store)).toEqual([])
  })

  it('keeps what was typed when redo is pressed straight after it', async () => {
    const store = await open()
    const id = store.addBlock('paragraph', { text: '' })
    store.addBlock('divider')
    store.undo()
    store.updateProp(id, 'text', 'Ohm')
    store.redo() // the divider is no longer a step ahead
    expect(store.pageTree.layout.map(b => b.props)).toEqual([{ text: 'Ohm' }])
  })

  it('goes back over every kind of change, one at a time, and forward again', async () => {
    const store = await open()
    const tabs = store.addBlock('tabs', { tabs: [{ id: 't1', blockIds: [] }] })
    const sim = store.addBlock('sim_physics', { url: '' })
    const child = store.addChildBlock(tabs, 't1', 'paragraph')
    const steps: (() => void)[] = [
      () => store.updateProp(child, 'text', 'Ohm'),
      () => store.toggleVisible(tabs),
      () => store.updateStyle(tabs, 'backgroundColor', '#ffffff'),
      () => store.moveBlock(0, 1),
      () => store.setCanvasMaxWidth('800px'),
      () => store.setSimulationType(sim, 'sim_signal'),
      () => store.updateGrid(sim, { w: 6 }),
      () => void store.addChildBlock(tabs, 't1', 'divider'),
      () => store.removeChildBlock(tabs, child),
      () => store.removeBlock(sim),
    ]
    const page = () => JSON.stringify(store.pageTree)
    const pages = [page()]
    for (const step of steps) {
      step()
      expect(page()).not.toBe(pages[pages.length - 1])
      pages.push(page())
    }
    for (const before of pages.slice(0, -1).reverse()) {
      store.undo()
      expect(page()).toBe(before)
    }
    for (const after of pages.slice(1)) {
      store.redo()
      expect(page()).toBe(after)
    }
  })

  it('keeps the last 50 steps', async () => {
    const store = await open()
    for (let i = 0; i < 55; i++) store.addBlock('divider')
    expect(store.undoStack).toHaveLength(50)
    for (let i = 0; i < 55; i++) store.undo()
    expect(store.pageTree.layout).toHaveLength(5)
  })
})

describe('blocks', () => {
  it('are added at the end, full width and visible', async () => {
    const store = await open()
    const id = store.addBlock('heading', { text: 'Volt' })
    store.addBlock('divider')
    expect(store.pageTree.layout[0]).toEqual({
      id,
      type: 'heading',
      grid: { x: 0, y: 0, w: 12, h: 4 },
      display_order: 0,
      visible: true,
      props: { text: 'Volt' },
      children: [],
    })
    expect(store.pageTree.layout[1]).toMatchObject({ display_order: 1, props: {} })
  })

  it('stay last for readers when added after others were removed', async () => {
    const store = await open()
    const [a, b, c, d] = ['A', 'B', 'C', 'D'].map(text => store.addBlock('heading', { text }))
    store.removeBlock(a)
    store.removeBlock(b)
    const e = store.addBlock('heading')
    // As pages/tutorial/[slug].vue sorts them
    const read = [...store.pageTree.layout].sort((x, y) => x.display_order - y.display_order)
    expect(ids(read)).toEqual([c, d, e])
  })

  it('do not share the default settings they were added with', async () => {
    const defaults = { tabs: [{ id: 't1', label: 'One', blockIds: [] as string[] }] }
    const store = await open()
    const first = store.addBlock('tabs', defaults)
    const second = store.addBlock('tabs', defaults)
    const child = store.addChildBlock(first, 't1', 'tabs', defaults)
    store.addChildBlock(child, 't1', 'heading')
    expect(defaults.tabs[0].blockIds).toEqual([])
    expect(propsOf(store.pageTree.layout[1]).tabs[0].blockIds).toEqual([])
    expect(store.pageTree.layout[1].id).toBe(second)
  })

  it('move, and are numbered in their new order', async () => {
    const store = await open()
    const [a, b, c] = ['A', 'B', 'C'].map(text => store.addBlock('heading', { text }))
    store.moveBlock(0, 2)
    expect(ids(store.pageTree.layout)).toEqual([b, c, a])
    expect(store.pageTree.layout.map(x => x.display_order)).toEqual([0, 1, 2])
  })

  it('leave the selection and the drawer when removed', async () => {
    const store = await open()
    const ui = useBuilderUIStore()
    const id = store.addBlock('heading')
    ui.selectBlock(id)
    ui.showDrawer(store.pageTree.layout[0])
    await flushPromises()
    expect(ui.openDrawer).toBe(true)
    store.removeBlock(id)
    expect(ui).toMatchObject({ selectedId: null, drawerBlock: null, openDrawer: false })
  })

  it('take a style, and lose it when the value is cleared', async () => {
    const store = await open()
    const id = store.addBlock('callout')
    store.updateStyle(id, 'color', 'red')
    store.updateStyle(id, 'padding', '8px')
    expect(store.pageTree.layout[0].style).toEqual({ color: 'red', padding: '8px' })
    store.updateStyle(id, 'color', '')
    expect(JSON.parse(JSON.stringify(store.pageTree.layout[0].style))).toEqual({ padding: '8px' })
  })

  it('are hidden and shown', async () => {
    const store = await open()
    const id = store.addBlock('callout')
    store.toggleVisible(id)
    expect(store.pageTree.layout[0].visible).toBe(false)
    store.toggleVisible(id)
    expect(store.pageTree.layout[0].visible).toBe(true)
  })

  it('are resized, and the page made narrower or full width', async () => {
    const store = await open()
    store.updateGrid(store.addBlock('image'), { w: 6 })
    expect(store.pageTree.layout[0].grid).toEqual({ x: 0, y: 0, w: 6, h: 4 })
    store.setCanvasMaxWidth('800px')
    expect(store.pageTree.canvas_max_width).toBe('800px')
    store.setCanvasMaxWidth('')
    expect(store.pageTree.canvas_max_width).toBeUndefined()
  })

  it('switch between simulation types only', async () => {
    const store = await open()
    const sim = store.addBlock('sim_physics', { url: 'https://phet.colorado.edu/', type: 'old' })
    const text = store.addBlock('paragraph')
    store.setSimulationType(sim, 'sim_signal')
    expect(store.pageTree.layout[0]).toMatchObject({ type: 'sim_signal' })
    expect(store.pageTree.layout[0].props).toEqual({ url: 'https://phet.colorado.edu/' })

    store.setSimulationType(sim, 'sim_control') // no old `type` in its settings now
    expect(types(store)).toEqual(['sim_control', 'paragraph'])

    const steps = store.undoStack.length
    store.setSimulationType(sim, 'sim_control') // already that type
    store.setSimulationType(sim, 'heading')
    store.setSimulationType(text, 'sim_signal')
    store.setSimulationType('gone', 'sim_signal')
    expect(types(store)).toEqual(['sim_control', 'paragraph'])
    expect(store.undoStack).toHaveLength(steps)
  })

  it('that are gone change nothing and leave nothing to undo', async () => {
    const store = await open()
    store.removeBlock('gone')
    store.updateProp('gone', 'text', 'x')
    store.updateStyle('gone', 'color', 'red')
    store.updateGrid('gone', { w: 6 })
    store.toggleVisible('gone')
    store.removeChildBlock('gone', 'gone')
    expect(store.addChildBlock('gone', 't1', 'heading')).toBe('')
    expect(store.pageTree).toEqual(onServer())
    expect(store.undoStack).toEqual([])
    expect(store.isDirty).toBe(false)
  })
})

describe.each([
  ['tabs', 'tabs'],
  ['accordion', 'items'],
])('blocks inside %s', (container, list) => {
  const slots = () => ({
    [list]: [
      { id: 's1', blockIds: [] },
      { id: 's2', blockIds: [] },
    ],
  })
  const held = (block: AnyBlock) =>
    propsOf(block)[list].map((s: { blockIds: string[] }) => s.blockIds)

  it('are added to the slot chosen, and removed from it', async () => {
    const store = await open()
    const parent = store.addBlock(container, slots())
    const a = store.addChildBlock(parent, 's1', 'heading', { text: 'A' })
    const b = store.addChildBlock(parent, 's2', 'paragraph')
    const c = store.addChildBlock(parent, 's2', 'image')
    const block = store.pageTree.layout[0]
    expect(block.children.map(x => [x.id, x.type, x.display_order])).toEqual([
      [a, 'heading', 0],
      [b, 'paragraph', 1],
      [c, 'image', 2],
    ])
    expect(block.children[0].props).toEqual({ text: 'A' })
    expect(held(block)).toEqual([[a], [b, c]])

    store.removeChildBlock(parent, b)
    store.removeChildBlock(parent, b) // already gone
    expect(ids(block.children)).toEqual([a, c])
    expect(held(block)).toEqual([[a], [c]])
    store.undo()
    expect(held(store.pageTree.layout[0])).toEqual([[a], [b, c]])
  })

  it('are deleted from the settings drawer too', async () => {
    const store = await open()
    const ui = useBuilderUIStore()
    const parent = store.addBlock(container, slots())
    const inner = store.addChildBlock(parent, 's1', container, slots())
    const deep = store.addChildBlock(inner, 's2', 'heading')
    const { children } = store.pageTree.layout[0]
    ui.showDrawer(children[0].children[0])

    store.removeBlock(deep) // what the drawer's Delete calls, at any depth
    expect(children[0].children).toEqual([])
    expect(held(children[0])).toEqual([[], []])
    expect(ui.drawerBlock).toBeNull()

    store.removeBlock(inner)
    expect(store.pageTree.layout[0].children).toEqual([])
    expect(held(store.pageTree.layout[0])).toEqual([[], []])
  })

  it('are changed and styled at any depth', async () => {
    const store = await open()
    const parent = store.addBlock(container, slots())
    const inner = store.addChildBlock(parent, 's1', container, slots())
    const deep = store.addChildBlock(inner, 's2', 'heading', { text: '' })
    store.updateProp(deep, 'text', 'Ohm')
    store.updateStyle(deep, 'color', 'red')
    store.updateGrid(deep, { w: 6 })
    store.toggleVisible(deep)
    expect(store.pageTree.layout[0].children[0].children[0]).toMatchObject({
      props: { text: 'Ohm' },
      style: { color: 'red' },
      grid: { w: 6 },
      visible: false,
    })
  })
})

describe('blocks inside a container without slots', () => {
  it('are kept as its children', async () => {
    const store = await open()
    const parent = store.addBlock('heading')
    // Seeded and older blocks may have no list of children
    delete (store.pageTree.layout[0] as Partial<AnyBlock>).children
    const child = store.addChildBlock(parent, 's1', 'image')
    expect(ids(store.pageTree.layout[0].children)).toEqual([child])
    store.removeChildBlock(parent, child)
    expect(store.pageTree.layout[0].children).toEqual([])
  })

  it('go in without a slot if theirs is gone', async () => {
    const store = await open()
    const parent = store.addBlock('tabs', { tabs: [{ id: 't1', blockIds: [] }] })
    const child = store.addChildBlock(parent, 'gone', 'image')
    expect(ids(store.pageTree.layout[0].children)).toEqual([child])
    expect(propsOf(store.pageTree.layout[0]).tabs[0].blockIds).toEqual([])
  })
})

describe('unsaved work', () => {
  it('is kept on the device and offered after a crash', async () => {
    const store = await open()
    store.updateProp(store.addBlock('heading', { text: '' }), 'text', 'Not saved')
    await typed('Not saved')

    const again = await reopen()
    expect(again.pendingRecovery).not.toBeNull()
    expect(types(again)).toEqual([])

    await again.resumeFromIDB()
    expect(again.pageTree.layout[0].props).toEqual({ text: 'Not saved' })
    expect(again).toMatchObject({ isDirty: true, syncedAt: null, pendingRecovery: null })
    again.undo() // the typing, although the tab crashed in the middle of it
    expect(again.pageTree.layout[0].props).toEqual({ text: '' })
    again.redo()
    expect(again.pageTree.layout[0].props).toEqual({ text: 'Not saved' })
  })

  it('carries the time of the last change, which the builder shows', async () => {
    const store = await open()
    const now = Date.now() + 60_000
    vi.spyOn(Date, 'now').mockReturnValue(now)
    store.addBlock('heading')
    // Once the copy is stored: it says "kept on this device"
    await vi.waitFor(() => expect(store.localSavedAt).toBe(now))
  })

  it('includes a block that was only just added', async () => {
    const store = await open()
    store.addBlock('heading')
    await localCopy(s => expect(s?.pageTree.layout).toHaveLength(1))
  })

  it.each<[string, (store: Store, tabs: string, child: string) => void]>([
    ['adding a block inside another', (s, tabs) => s.addChildBlock(tabs, 't1', 'image')],
    ['removing one inside another', (s, tabs, child) => s.removeChildBlock(tabs, child)],
    ['removing a block', (s, tabs) => s.removeBlock(tabs)],
    ['moving a block', s => s.moveBlock(0, 1)],
    ['a setting', (s, _, child) => s.updateProp(child, 'text', 'Ohm')],
    ['a style', (s, tabs) => s.updateStyle(tabs, 'color', 'red')],
    ['a size', (s, tabs) => s.updateGrid(tabs, { w: 6 })],
    ['the page width', s => s.setCanvasMaxWidth('800px')],
    ['a simulation type', s => s.setSimulationType(s.pageTree.layout[1].id, 'sim_signal')],
    ['hiding a block', (s, tabs) => s.toggleVisible(tabs)],
    ['an undo', s => s.undo()],
    [
      'a redo',
      s => {
        s.undo()
        s.redo()
      },
    ],
  ])('is on the device at once: %s', async (_, change) => {
    vi.spyOn(api, 'put').mockResolvedValue({ data: {} })
    const store = await open()
    const tabs = store.addBlock('tabs', { tabs: [{ id: 't1', blockIds: [] }] })
    store.addBlock('sim_physics')
    const child = store.addChildBlock(tabs, 't1', 'heading')
    await store.saveManual()
    expect(store).toMatchObject({ isDirty: false, syncedAt: expect.any(Number) })

    change(store, tabs, child)
    expect(store).toMatchObject({ isDirty: true, syncedAt: null })
    await localCopy(s => {
      expect(s?.syncedAt).toBeNull()
      expect(JSON.stringify(s?.pageTree)).toBe(JSON.stringify(store.pageTree))
    })
  })

  it('can be thrown away for the saved version', async () => {
    const store = await open()
    store.updateProp(store.addBlock('heading'), 'text', 'Not saved')
    await typed('Not saved')
    const again = await reopen()
    await again.discardIDBAndLoad()
    expect(again.pendingRecovery).toBeNull()
    expect(again.isDirty).toBe(false)
    expect(await idbLoad(ID)).toBeNull()
  })

  it('is offered only for its own tutorial', async () => {
    const store = await open()
    store.addBlock('heading')
    await localCopy(s => expect(s?.pageTree.layout).toHaveLength(1))
    store.reset()
    await store.loadTutorial(OTHER)
    expect(store.pendingRecovery).toBeNull()
    await store.loadTutorial(ID)
    expect(store.pendingRecovery).toMatchObject({ tutorialId: ID })
  })

  it('is offered with its age, whatever the server has', async () => {
    const page = { schema_version: '1.8', layout: [] }
    await idbPersist(ID, page, [], [], null)
    const { savedAt } = (await idbLoad(ID))!
    const store = await open()
    expect(store.pendingRecovery?.savedAt).toBe(savedAt)
    expect(api.get).not.toHaveBeenCalled()
    await store.resumeFromIDB()
    expect(store.localSavedAt).toBe(savedAt)
  })

  it('comes back in the current format, its history too', async () => {
    const old = (diagram: string) =>
      ({
        schema_version: '1.0',
        layout: [{ id: 'a', type: 'mermaid', visible: true, props: { diagram }, children: [] }],
      }) as unknown as PageTree
    await idbPersist(ID, old('now'), [old('before')], [old('after')], null)
    const store = await open()
    await store.resumeFromIDB()

    const now = { schema_version: '1.8', layout: [{ props: { diagram_source: 'now' } }] }
    expect(store.pageTree).toMatchObject(now)
    store.undo()
    expect(store.pageTree).toMatchObject({
      ...now,
      layout: [{ props: { diagram_source: 'before' } }],
    })
    store.redo()
    store.redo()
    expect(store.pageTree).toMatchObject({
      ...now,
      layout: [{ props: { diagram_source: 'after' } }],
    })
  })

  it('that cannot be read can still be thrown away', async () => {
    await idbPersist(ID, undefined as unknown as PageTree, [], [], null)
    const store = await open()
    await expect(store.resumeFromIDB()).rejects.toThrow()
    expect(store.pendingRecovery).not.toBeNull()
    expect(store.pageTree.layout).toEqual([])
    await store.discardIDBAndLoad()
    expect(store.pendingRecovery).toBeNull()
    expect(store.pageTree).toEqual(onServer())
  })

  it('is only offered: without it, resume and discard do nothing', async () => {
    const store = await open()
    const requests = vi.mocked(api.get).mock.calls.length
    await store.resumeFromIDB()
    await store.discardIDBAndLoad()
    store.reset()
    await store.discardIDBAndLoad()
    expect(store.isDirty).toBe(false)
    expect(api.get).toHaveBeenCalledTimes(requests)
  })

  it('is offered only to the person who made it', async () => {
    const auth = useAuthStore()
    auth.user = { id: 'ann' } as never
    const store = await open()
    store.addBlock('paragraph', { text: 'By Ann' })
    await vi.waitFor(async () => expect(await idbLoad(ID, 'ann')).not.toBeNull())
    const next = async (id: string) => {
      setActivePinia(createPinia())
      useAuthStore().user = { id } as never
      return (await open()).pendingRecovery?.pageTree.layout.length
    }
    expect(await next('bob')).toBeUndefined()
    expect(await next('ann')).toBe(1)
    await idbClear(ID, 'ann')
  })

  it("says so when the browser won't keep it", async () => {
    const store = await open()
    const full = noStorage()
    store.addBlock('paragraph')
    await flushPromises()
    expect(store.notKept).toBe(true)
    full.mockRestore()
    store.addBlock('paragraph')
    await vi.waitFor(() => expect(store.notKept).toBe(false))
  })

  it('stays at sign-out, and copies of saved pages go', async () => {
    const page: PageTree = { schema_version: '1.8', layout: [] }
    await idbPersist(ID, page, [], [], null, undefined, 'ann')
    await idbPersist(OTHER, page, [], [], Date.now(), undefined, 'ann')
    await idbForgetSaved()
    expect(await idbLoad(ID, 'ann')).not.toBeNull()
    expect(await idbLoad(OTHER, 'ann')).toBeNull()
    await idbClear(ID, 'ann')
  })

  it('is written nowhere before a tutorial is open', async () => {
    const store = useBuilderStore()
    store.addBlock('heading')
    expect(store.localSavedAt).toBeNull()
  })
})

describe('throwing unsaved work away', () => {
  async function withLocalCopy() {
    await idbPersist(ID, { schema_version: '1.8', layout: [] }, [], [], null)
    return open()
  }

  // The builder page opens as soon as nothing is left to recover.
  it('waits for the saved version before the builder opens', async () => {
    const store = await withLocalCopy()
    const page = answerLater<{ data: PageTree }>()
    vi.mocked(api.get).mockReturnValueOnce(page.promise)
    const done = store.discardIDBAndLoad()
    await flushPromises()
    expect(store.pendingRecovery).not.toBeNull()
    page.arrive({ data: onServer() })
    await done
    expect(store.pendingRecovery).toBeNull()
  })

  it('keeps it, and the choice, when the saved version does not load', async () => {
    const store = await withLocalCopy()
    vi.mocked(api.get).mockRejectedValueOnce(new Error('offline'))
    await expect(store.discardIDBAndLoad()).rejects.toThrow('offline')
    expect(store.pendingRecovery).not.toBeNull()
    expect(await idbLoad(ID)).not.toBeNull()
    await store.discardIDBAndLoad() // back online
    expect(store.pendingRecovery).toBeNull()
    expect(await idbLoad(ID)).toBeNull()
  })

  it('stops if the author resumes it after all', async () => {
    const store = await withLocalCopy()
    const page = answerLater<{ data: PageTree }>()
    vi.mocked(api.get).mockReturnValueOnce(page.promise)
    const done = store.discardIDBAndLoad()
    await store.resumeFromIDB()
    store.addBlock('heading')
    page.arrive({ data: onServer() })
    await done
    expect(types(store)).toEqual(['heading'])
    expect(store.isDirty).toBe(true)
    await localCopy(s => expect(s?.pageTree.layout).toHaveLength(1))
  })

  it('goes on when the browser will not delete it', async () => {
    const store = await withLocalCopy()
    noStorage()
    await store.discardIDBAndLoad()
    expect(store.pendingRecovery).toBeNull()
  })
})

describe('opening a tutorial', () => {
  it('shows the saved page, brought to the current format', async () => {
    vi.mocked(api.get).mockResolvedValueOnce({
      data: {
        schema_version: '1.0',
        layout: [{ id: 'a', type: 'mermaid', props: { diagram: 'x' }, children: [] }],
      },
    })
    const store = await open()
    expect(api.get).toHaveBeenCalledExactlyOnceWith(`/tutorials/${ID}/page-tree`)
    expect(store.pageTree).toMatchObject({
      schema_version: '1.8',
      layout: [{ props: { diagram_source: 'x' } }],
    })
    expect(store).toMatchObject({ isDirty: false, syncedAt: expect.any(Number) })
  })

  it('reads the server although the browser keeps nothing, and edits go on', async () => {
    noStorage()
    const store = await open()
    expect(store.pendingRecovery).toBeNull()
    store.addBlock('heading')
    await flushPromises()
    expect(types(store)).toEqual(['heading'])
    expect(store.isDirty).toBe(true)
  })

  it('passes on why the server refused it', async () => {
    vi.mocked(api.get).mockRejectedValueOnce(refused(423, 'tutorial-locked', 'Ann is editing.'))
    await expect(open()).rejects.toMatchObject({ response: { status: 423 } })
  })

  it('ignores the page of the tutorial left meanwhile', async () => {
    const first = answerLater<{ data: PageTree }>()
    vi.mocked(api.get).mockReturnValueOnce(first.promise)
    const store = useBuilderStore()
    const slow = store.loadTutorial(ID)
    await vi.waitFor(() => expect(api.get).toHaveBeenCalled())
    await store.loadTutorial(OTHER)
    store.addBlock('heading')
    first.arrive({ data: { schema_version: '1.8', layout: [] } })
    await slow
    expect(store.tutorialId).toBe(OTHER)
    expect(types(store)).toEqual(['heading'])
    expect(store.isDirty).toBe(true)
  })

  it('ignores the local copy of the tutorial left meanwhile', async () => {
    await idbPersist(ID, onServer(), [], [], null)
    const store = useBuilderStore()
    const slow = store.loadTutorial(ID)
    await store.loadTutorial(OTHER)
    await slow
    expect(store.pendingRecovery).toBeNull()
  })

  it('forgets a step of typing under way in the page it replaces', async () => {
    vi.spyOn(api, 'put').mockResolvedValue({ data: {} })
    const store = await open()
    const id = store.addBlock('paragraph')
    await store.saveManual()
    fakeTimers()
    store.updateProp(id, 'text', 'Ohm')
    await store.loadTutorial(OTHER)
    vi.advanceTimersByTime(TYPING_PAUSE)
    expect(store.undoStack).toEqual([])
    expect(store.isDirty).toBe(false)
  })
})

describe('saving', () => {
  let put: Spy
  beforeEach(() => {
    put = spyOn('put').mockResolvedValue({ data: { version_id: 'v2' } })
  })

  it('makes a version, and the local copy is no longer offered', async () => {
    const store = await open()
    store.updateProp(store.addBlock('heading'), 'text', 'Not saved')
    await typed('Not saved')
    expect(await store.saveManual('Draft 2')).toBe('v2')
    expect(put).toHaveBeenCalledExactlyOnceWith(
      `/tutorials/${ID}/page-tree`,
      expect.objectContaining({
        schema_version: '1.8',
        layout: [expect.objectContaining({ type: 'heading', props: { text: 'Not saved' } })],
        _save_type: 'manual',
        _label: 'Draft 2',
      }),
    )
    expect(store).toMatchObject({ isDirty: false, syncedAt: expect.any(Number) })
    expect((await reopen()).pendingRecovery).toBeNull()
  })

  it('sends no name unless there is one, and nothing without a tutorial', async () => {
    const store = useBuilderStore()
    expect(await store.saveManual()).toBeUndefined()
    expect(put).not.toHaveBeenCalled()
    await open()
    await store.saveManual()
    expect(put).toHaveBeenCalledWith(expect.any(String), expect.objectContaining({ _label: null }))
  })

  it.each([
    ['a network failure', new Error('offline')],
    ['a lost lock', refused(423, 'lock-needed', 'No active lock — acquire lock before saving')],
    [
      'a page that is too large',
      refused(422, 'validation-failed', 'The page is too large to save: at most 16 MB'),
    ],
    [
      'a page nested too deeply',
      refused(422, 'validation-failed', 'The page is nested more than 150 levels deep'),
    ],
  ])('leaves the work unsaved after %s, and passes the reason on', async (_, reason) => {
    put.mockRejectedValue(reason)
    const store = await open()
    store.addBlock('heading')
    await expect(store.saveManual()).rejects.toBe(reason)
    expect(store.saveFailed).toBe(true)
    expect(store).toMatchObject({ isDirty: true, isSaving: false, syncedAt: null })
    expect((await reopen()).pendingRecovery?.pageTree.layout).toHaveLength(1)
  })

  it('leaves a change made meanwhile unsaved', async () => {
    const answer = answerLater()
    put.mockReturnValueOnce(answer.promise)
    const store = await open()
    const id = store.addBlock('heading')
    const saving = store.saveManual()
    expect(store.isSaving).toBe(true)
    store.updateProp(id, 'text', 'Written while it saved')
    answer.arrive({ data: { version_id: 'v2' } })
    expect(await saving).toBe('v2')

    expect(store).toMatchObject({ isDirty: true, isSaving: false, syncedAt: null })
    const again = await reopen()
    expect(again.pendingRecovery?.pageTree.layout[0].props).toEqual({
      text: 'Written while it saved',
    })
  })

  it('leaves a change made as the local copy is deleted unsaved too', async () => {
    const store = await open()
    const id = store.addBlock('heading')
    await localCopy(s => expect(s?.pageTree.layout).toHaveLength(1))
    const drop = vi.spyOn(IDBObjectStore.prototype, 'delete').mockImplementationOnce(function (
      this: IDBObjectStore,
      key,
    ) {
      store.updateProp(id, 'text', 'At the last moment')
      return this.delete(key)
    })
    await store.saveManual()
    expect(drop).toHaveBeenCalled()
    expect(store).toMatchObject({ isDirty: true, syncedAt: null })
    await typed('At the last moment')
    expect((await reopen()).pendingRecovery).not.toBeNull()
  })

  it('counts typing just before it as saved', async () => {
    const store = await open()
    const id = store.addBlock('heading', { text: '' })
    fakeTimers()
    store.updateProp(id, 'text', 'Ohm')
    await store.saveManual()
    vi.advanceTimersByTime(TYPING_PAUSE)
    await flushPromises()
    expect(store).toMatchObject({ isDirty: false, syncedAt: expect.any(Number) })
    expect(await idbLoad(ID)).toBeNull()
    store.undo()
    expect(store.pageTree.layout[0].props).toEqual({ text: '' })
  })

  it('succeeds although the browser keeps nothing', async () => {
    noStorage()
    const store = await open()
    store.addBlock('heading')
    expect(await store.saveManual()).toBe('v2')
    expect(store.isDirty).toBe(false)
  })

  it('twice at once is under way until both are done', async () => {
    const [first, second] = [answerLater(), answerLater()]
    put.mockReturnValueOnce(first.promise).mockReturnValueOnce(second.promise)
    const store = await open()
    store.addBlock('heading')
    const one = store.saveManual()
    store.addBlock('divider')
    const two = store.saveManual()
    first.arrive({ data: { version_id: 'v2' } })
    expect(await one).toBe('v2')
    expect(store).toMatchObject({ isSaving: true, isDirty: true })
    second.arrive({ data: { version_id: 'v3' } })
    expect(await two).toBe('v3')
    expect(store).toMatchObject({ isSaving: false, isDirty: false })
  })

  it('that ends in another tutorial leaves that one as it is', async () => {
    const answer = answerLater()
    put.mockReturnValueOnce(answer.promise)
    const store = await open()
    store.addBlock('heading')
    const saving = store.saveManual()
    store.reset()
    await store.loadTutorial(OTHER)
    store.addBlock('divider')
    answer.arrive({ data: {} })
    expect(await saving).toBeUndefined()
    expect(store).toMatchObject({ tutorialId: OTHER, isDirty: true, syncedAt: null })
    // The one that was saved has nothing left to recover
    await localCopy(s => expect(s).toBeNull())
  })
})

describe('a newer version on the server', () => {
  const at = (id: string, tree = onServer()) => ({ data: tree, headers: { 'x-page-version': id } })
  const newer = refused(409, 'edited-meanwhile', 'A newer version was saved', {
    version_id: 'v5',
    version_number: 5,
    saved_at: '2026-12-27T18:02:00Z',
    saved_by: 'editor',
  })
  const bases = (put: Spy) => put.mock.calls.map(c => (c[1] as any)._base_version_id)

  it('is not replaced without a question, and is after one', async () => {
    vi.mocked(api.get).mockResolvedValue(at('v1'))
    const put = spyOn('put').mockResolvedValueOnce({ data: { version_id: 'v2' } })
    const store = await open()
    store.addBlock('heading')
    await store.saveManual()

    put.mockRejectedValueOnce(newer)
    store.addBlock('divider')
    await expect(store.saveManual()).rejects.toBe(newer)
    expect(store.newerVersion).toMatchObject({ id: 'v5', number: 5, savedBy: 'editor' })
    expect(store).toMatchObject({ isDirty: true, isSaving: false })

    put.mockResolvedValueOnce({ data: { version_id: 'v6' } })
    expect(await store.saveManual(undefined, true)).toBe('v6')
    expect(bases(put)).toEqual(['v1', 'v2', 'v5'])
    expect(store).toMatchObject({ isDirty: false, newerVersion: null })
  })

  it('is noticed too when the page comes back from the local copy', async () => {
    vi.mocked(api.get).mockResolvedValue(at('v1'))
    const store = await open()
    store.addBlock('heading')
    await localCopy(s => expect(s?.baseVersionId).toBe('v1'))
    const again = await reopen()
    await again.resumeFromIDB()
    const put = spyOn('put').mockResolvedValue({ data: { version_id: 'v6' } })
    await again.saveManual()
    expect(bases(put)).toEqual(['v1'])
  })

  it('is our own if the page changed while it was saved', async () => {
    vi.mocked(api.get).mockResolvedValue(at('v1'))
    const answer = answerLater<{ data: { version_id: string } }>()
    spyOn('put').mockReturnValue(answer.promise as never)
    const store = await open()
    store.addBlock('heading')
    const saving = store.saveManual()
    store.addBlock('divider')
    answer.arrive({ data: { version_id: 'v2' } })
    await saving
    await localCopy(s => expect(s).toMatchObject({ baseVersionId: 'v2', syncedAt: null }))
  })

  it('is looked for after the lock went missing and was taken again', async () => {
    vi.mocked(api.get).mockResolvedValue(at('v1'))
    const post = spyOn('post').mockResolvedValue({ data: {} })
    const gone = refused(423, 'lock-needed', 'No active lock')
    const put = spyOn('put').mockRejectedValueOnce(gone).mockRejectedValueOnce(newer)
    const store = await open()
    store.addBlock('heading')
    await expect(store.saveManual()).rejects.toBe(newer)
    expect(post).toHaveBeenCalledExactlyOnceWith(`/tutorials/${ID}/lock/acquire`)
    expect(bases(put)).toEqual(['v1', 'v1'])

    const taken = refused(423, 'tutorial-locked', 'Ada is editing')
    put.mockRejectedValueOnce(gone)
    post.mockRejectedValueOnce(taken)
    await expect(store.saveManual()).rejects.toBe(taken)
  })
})

describe('the editing lock', () => {
  const held = refused(423, 'tutorial-locked', 'Ann is editing.', {
    locked_by: 'Ann',
    locked_by_id: 'u2',
    since: '',
  })
  const expired = refused(404, 'not-found', 'Lock not found')
  const lock = `/tutorials/${ID}/lock`
  let post: Spy
  let put: Spy
  let remove: Spy
  beforeEach(() => {
    post = spyOn('post').mockResolvedValue({ data: {} })
    put = spyOn('put').mockResolvedValue({ data: {} })
    remove = spyOn('delete').mockResolvedValue({ data: {} })
  })

  it('needs a tutorial', async () => {
    const store = useBuilderStore()
    expect(await store.acquireLock()).toBe(false)
    await store.releaseLock()
    expect(post).not.toHaveBeenCalled()
    expect(remove).not.toHaveBeenCalled()
  })

  it('says who holds it when it is taken', async () => {
    useAuthStore().user = { id: 'u1' } as User
    post.mockRejectedValue(held)
    const store = await open()
    expect(await store.acquireLock()).toBe(false)
    expect(store.lockInfo).toMatchObject({ locked_by: 'Ann' })
    expect(remove).not.toHaveBeenCalled()
  })

  it.each([
    ['a network failure', new Error('offline')],
    ['a refusal', refused(403, 'forbidden', 'Not yours')],
  ])('is not taken after %s, and nobody is named', async (_, reason) => {
    post.mockRejectedValue(reason)
    const store = await open()
    expect(await store.acquireLock()).toBe(false)
    expect(store.lockInfo).toBeNull()
  })

  describe("that is the author's own, left by another tab", () => {
    const own = refused(423, 'tutorial-locked', 'You are editing.', {
      locked_by: 'Me',
      locked_by_id: 'u1',
      since: '',
    })
    beforeEach(() => {
      useAuthStore().user = { id: 'u1' } as User
    })

    it('is taken over, and renewed', async () => {
      post.mockRejectedValueOnce(own)
      const store = await open()
      fakeTimers()
      expect(await store.acquireLock()).toBe(true)
      expect(remove).toHaveBeenCalledExactlyOnceWith(`${lock}/release`)
      expect(store.lockInfo).toBeNull()
      await vi.advanceTimersByTimeAsync(HEARTBEAT)
      expect(put).toHaveBeenCalledExactlyOnceWith(`${lock}/heartbeat`)
    })

    it('stays closed if someone else is quicker', async () => {
      post.mockRejectedValueOnce(own).mockRejectedValueOnce(held)
      const store = await open()
      expect(await store.acquireLock()).toBe(false)
      expect(store.lockInfo).not.toBeNull()
    })

    it.each(['taken', 'refused'])(
      'is left alone if the author leaves before it is %s',
      async how => {
        const answer = answerLater()
        post.mockRejectedValueOnce(own).mockReturnValueOnce(answer.promise)
        const store = await open()
        const taking = store.acquireLock()
        await flushPromises()
        store.reset()
        if (how === 'taken') answer.arrive({ data: {} })
        else answer.fail(held)
        expect(await taking).toBe(false)
        expect(store.lockInfo).toBeNull()
        expect(remove).toHaveBeenCalledTimes(how === 'taken' ? 2 : 1)
      },
    )
  })

  it('sends a heartbeat every five minutes until it is released', async () => {
    const store = await open()
    fakeTimers()
    expect(await store.acquireLock()).toBe(true)
    await vi.advanceTimersByTimeAsync(2 * HEARTBEAT)
    expect(put).toHaveBeenCalledTimes(2)
    remove.mockRejectedValue(refused(403, 'forbidden', 'You do not hold this lock')) // it had gone: no matter
    await store.releaseLock()
    expect(remove).toHaveBeenCalledExactlyOnceWith(`${lock}/release`)
    await vi.advanceTimersByTimeAsync(2 * HEARTBEAT)
    expect(put).toHaveBeenCalledTimes(2)
  })

  it('is taken again if it expired, and reported lost if someone else has it', async () => {
    put.mockRejectedValue(expired)
    const store = await open()
    fakeTimers()
    await store.acquireLock()
    await vi.advanceTimersByTimeAsync(HEARTBEAT)
    expect(post).toHaveBeenCalledTimes(2)
    expect(store.lockLost).toBe(false)

    post.mockRejectedValue(held)
    await vi.advanceTimersByTimeAsync(HEARTBEAT)
    await flushPromises()
    expect(store.lockLost).toBe(true)
    await vi.advanceTimersByTimeAsync(2 * HEARTBEAT)
    expect(put).toHaveBeenCalledTimes(2) // it stopped trying
  })

  it('survives a loss of connection, and is asked for again every 30 seconds', async () => {
    const store = await open()
    fakeTimers()
    await store.acquireLock()
    put.mockRejectedValue(new Error('offline'))
    await vi.advanceTimersByTimeAsync(HEARTBEAT + 60_000)
    expect(put).toHaveBeenCalledTimes(3)
    expect(store.lockLost).toBe(false)
    put.mockReset().mockResolvedValue({ data: {} })
    await vi.advanceTimersByTimeAsync(30_000)
    expect(put).toHaveBeenCalledOnce()
    await vi.advanceTimersByTimeAsync(HEARTBEAT)
    expect(put).toHaveBeenCalledTimes(2) // back to its own pace
    expect(post).toHaveBeenCalledOnce()
  })

  it("isn't lost to another window of the author's", async () => {
    useAuthStore().user = { id: 'u2' } as never
    put.mockRejectedValue(expired)
    const store = await open()
    fakeTimers()
    await store.acquireLock()
    post.mockRejectedValue(held)
    await vi.advanceTimersByTimeAsync(HEARTBEAT)
    expect(store.lockLost).toBe(false)
  })

  it('is given back only after a save under way', async () => {
    const saving = answerLater<{ data: object }>()
    const store = await open()
    await store.acquireLock()
    put.mockReturnValueOnce(saving.promise)
    const saved = store.saveManual()
    const left = store.releaseLock()
    store.reset()
    await flushPromises()
    expect(remove).not.toHaveBeenCalled()
    saving.arrive({ data: { version_id: 'v2' } })
    await Promise.all([saved, left])
    expect(remove).toHaveBeenCalledExactlyOnceWith(`${lock}/release`)
  })

  it('is given back if the author left before the server gave it', async () => {
    const answer = answerLater()
    post.mockReturnValueOnce(answer.promise)
    const store = await open()
    fakeTimers()
    const taking = store.acquireLock()
    store.reset()
    await store.loadTutorial(OTHER)
    answer.arrive({ data: {} })
    expect(await taking).toBe(false)
    expect(remove).toHaveBeenCalledExactlyOnceWith(`${lock}/release`)
    await vi.advanceTimersByTimeAsync(HEARTBEAT)
    expect(put).not.toHaveBeenCalled()
  })

  it('waits for its own release when the same tutorial is opened again', async () => {
    const answer = answerLater()
    const store = await open()
    await store.acquireLock()
    remove.mockReturnValueOnce(answer.promise)
    void store.releaseLock()
    store.reset()
    post.mockClear()

    await store.loadTutorial(ID)
    const taking = store.acquireLock()
    await flushPromises()
    expect(post).not.toHaveBeenCalled()
    answer.arrive({ data: {} })
    expect(await taking).toBe(true)
    expect(post).toHaveBeenCalledOnce()
  })

  it('refused after the author left says nothing about the next tutorial', async () => {
    const answer = answerLater()
    post.mockReturnValueOnce(answer.promise)
    const store = await open()
    const taking = store.acquireLock()
    store.reset()
    await store.loadTutorial(OTHER)
    answer.fail(held)
    expect(await taking).toBe(false)
    expect(store.lockInfo).toBeNull()
  })

  describe('when a heartbeat fails after the author left', () => {
    /** One tutorial's heartbeat is under way when the next one opens. */
    async function leaveDuringHeartbeat() {
      const beat = answerLater()
      put.mockReturnValueOnce(beat.promise)
      const store = await open()
      fakeTimers()
      await store.acquireLock()
      await vi.advanceTimersByTimeAsync(HEARTBEAT)
      return { store, beat }
    }
    async function openOther(store: Store) {
      await store.releaseLock()
      store.reset()
      await store.loadTutorial(OTHER)
      await store.acquireLock()
    }

    it('does not take the lock again', async () => {
      const { store, beat } = await leaveDuringHeartbeat()
      await openOther(store)
      beat.fail(expired)
      await flushPromises()
      expect(post.mock.calls.map(c => c[0])).toEqual([
        `${lock}/acquire`,
        `/tutorials/${OTHER}/lock/acquire`,
      ])
    })

    it.each(['taken', 'refused'])(
      'does not touch the next one when the lock is then %s',
      async how => {
        const { store, beat } = await leaveDuringHeartbeat()
        const again = answerLater()
        post.mockReturnValueOnce(again.promise)
        beat.fail(expired)
        await flushPromises()
        await openOther(store)
        remove.mockClear()
        if (how === 'taken') again.arrive({ data: {} })
        else again.fail(held)
        await flushPromises()

        expect(store.lockLost).toBe(false)
        expect(remove.mock.calls).toEqual(how === 'taken' ? [[`${lock}/release`]] : [])
        put.mockClear()
        await vi.advanceTimersByTimeAsync(HEARTBEAT)
        expect(put.mock.calls).toEqual([[`/tutorials/${OTHER}/lock/heartbeat`]])
      },
    )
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

describe('leaving the builder', () => {
  it('leaves nothing behind for the next tutorial, and no timer running', async () => {
    vi.spyOn(api, 'post').mockResolvedValue({ data: {} })
    const put = vi.spyOn(api, 'put').mockResolvedValue({ data: {} })
    const store = await open()
    const ui = useBuilderUIStore()
    fakeTimers()
    await store.acquireLock()
    const id = store.addBlock('heading')
    ui.selectBlock(id)
    store.updateProp(id, 'text', 'Ohm')
    store.reset()
    await vi.advanceTimersByTimeAsync(HEARTBEAT)

    expect(put).not.toHaveBeenCalled()
    expect(ui.selectedId).toBeNull()
    expect(store).toMatchObject({
      tutorialId: null,
      pageTree: { layout: [] },
      undoStack: [],
      redoStack: [],
      isDirty: false,
      lockLost: false,
      localSavedAt: null,
      syncedAt: null,
      pendingRecovery: null,
    })
  })
})

describe('the settings drawer', () => {
  const field = (value: string) => ({ questions: [{ question_text: value }] })

  it('follows its block through undo and redo, and starts its panel afresh', async () => {
    const store = await open()
    const ui = useBuilderUIStore()
    const id = store.addBlock('quiz', field('Old'))
    ui.showDrawer(store.pageTree.layout[0])
    store.updateProp(id, 'questions', field('New').questions)
    const before = ui.drawerRefreshes

    store.undo()
    expect(ui.drawerBlock).toBe(store.pageTree.layout[0])
    expect(ui.drawerBlock?.props).toEqual(field('Old'))
    store.redo()
    expect(ui.drawerBlock?.props).toEqual(field('New'))
    expect(ui.drawerRefreshes).toBe(before + 2)
  })

  it('closes when undo takes its block away', async () => {
    const store = await open()
    const ui = useBuilderUIStore()
    const id = store.addBlock('quiz')
    ui.selectBlock(id)
    ui.showDrawer(store.pageTree.layout[0])
    store.undo()
    expect(ui).toMatchObject({ drawerBlock: null, openDrawer: false, selectedId: null })
  })
})

describe('typing with a long history', () => {
  it('copies the page, not the history, at each key press', async () => {
    const store = await open()
    const id = store.addBlock('paragraph', { text: '' })
    for (let i = 0; i < 60; i++) store.addBlock('heading')
    store.updateProp(id, 'text', 'a')
    const copies = vi.spyOn(JSON, 'stringify')
    store.updateProp(id, 'text', 'ab')
    expect(copies).toHaveBeenCalledOnce()
    copies.mockRestore()
    await localCopy(s => {
      expect(s?.pageTree.layout[0].props).toEqual({ text: 'ab' })
      expect(s?.undoStack).toHaveLength(50)
    })
  })
})

describe('while the builder takes no input', () => {
  it('changes nothing and saves nothing, until it takes input again', async () => {
    const store = await open()
    store.addBlock('tabs')
    store.addBlock('divider')
    store.undo() // so there is a step to redo, too
    const before = JSON.stringify(store.pageTree)
    const put = vi.spyOn(api, 'put').mockResolvedValue({ data: {} })
    const id = store.pageTree.layout[0]!.id

    store.setInputBlocked(true)
    store.addBlock('paragraph')
    expect(store.addChildBlock(id, 'tab-1', 'paragraph')).toBe('')
    store.removeChildBlock(id, 'child')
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
