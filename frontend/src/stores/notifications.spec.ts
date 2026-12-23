import { flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import api from '@/composables/useApi'
import { CLOSE_SESSION_ENDED } from '@/utils/socketCodes'
import { useAuthStore } from './auth'
import { useNotificationStore, type AppNotification } from './notifications'

const note = (id: string, read = false): AppNotification => ({
  id,
  message: `Message ${id}`,
  event: 'tutorial.approved',
  tutorial_id: 't1',
  read,
  created_at: '2026-12-22T10:00:00Z',
})

class FakeSocket {
  static opened: FakeSocket[] = []
  readyState = 1
  onmessage?: (event: { data: string }) => void
  onclose?: (event: { code: number }) => void
  onerror?: () => void
  close = vi.fn(() => {
    this.readyState = 3
  })
  constructor(readonly url: string) {
    FakeSocket.opened.push(this)
  }
}

type Store = ReturnType<typeof useNotificationStore>
async function connected(): Promise<{ store: Store; socket: FakeSocket }> {
  const store = useNotificationStore()
  await store.connect()
  return { store, socket: FakeSocket.opened[FakeSocket.opened.length - 1] }
}

beforeEach(() => {
  setActivePinia(createPinia())
  FakeSocket.opened = []
  vi.stubGlobal('WebSocket', FakeSocket)
  vi.spyOn(api, 'post').mockResolvedValue({ data: { ticket: 'a/ticket' } })
  vi.spyOn(api, 'put').mockResolvedValue({ data: {} })
})
afterEach(() => {
  vi.unstubAllGlobals()
})

describe('the list', () => {
  it('comes from the server, with the number not read', async () => {
    vi.spyOn(api, 'get').mockResolvedValue({
      data: { data: [note('1'), note('2', true), note('3')], meta: { total: 3 } },
    })
    const store = useNotificationStore()
    await store.load()
    expect(api.get).toHaveBeenCalledWith('/notifications', { params: { per_page: 50 } })
    expect(store.notifications.map(n => n.id)).toEqual(['1', '2', '3'])
    expect(store.unreadCount).toBe(2)
  })

  it('is empty when the answer is not a list, and stays when there is no answer', async () => {
    const store = useNotificationStore()
    store.notifications = [note('1')]
    const get = vi.spyOn(api, 'get').mockRejectedValue(new Error('offline'))
    await store.load()
    expect(store.unreadCount).toBe(1)
    get.mockResolvedValue({ data: '<html>' })
    await store.load()
    expect(store.notifications).toEqual([])
  })

  it.each(['online', 'offline'])('marks one or all as read at once, %s', async network => {
    if (network === 'offline') vi.mocked(api.put).mockRejectedValue(new Error('offline'))
    const store = useNotificationStore()
    store.notifications = [note('1'), note('2'), note('3')]
    await store.markRead('2')
    expect(store.notifications.map(n => n.read)).toEqual([false, true, false])
    await store.markRead('gone')
    expect(store.unreadCount).toBe(2)
    await store.markAllRead()
    expect(store.unreadCount).toBe(0)
    expect(vi.mocked(api.put).mock.calls.map(c => c[0])).toEqual([
      '/notifications/2/read',
      '/notifications/gone/read',
      '/notifications/read-all',
    ])
  })
})

describe('the live connection', () => {
  it.each([
    ['http:', 'ws:'],
    ['https:', 'wss:'],
  ])('from a page on %s opens with a ticket, never the token', async (page, socketProtocol) => {
    vi.stubGlobal('location', { protocol: page, host: 'techlearn.example' })
    useAuthStore().accessToken = 'secret-token'
    const { socket } = await connected()
    expect(api.post).toHaveBeenCalledExactlyOnceWith('/notifications/ws-ticket')
    expect(socket.url).toBe(
      `${socketProtocol}//techlearn.example/ws/notifications?ticket=a%2Fticket`,
    )
  })

  it('opens once, and again after it closed or failed', async () => {
    const store = useNotificationStore()
    await Promise.all([store.connect(), store.connect()])
    await store.connect()
    expect(FakeSocket.opened).toHaveLength(1)
    FakeSocket.opened[0].onclose?.({ code: 1006 })
    await store.connect()
    expect(FakeSocket.opened).toHaveLength(2)
    FakeSocket.opened[1].onerror?.()
    await store.connect()
    expect(FakeSocket.opened).toHaveLength(3)
  })

  it('does not open without a ticket, and may be tried again', async () => {
    vi.mocked(api.post).mockRejectedValueOnce(new Error('offline'))
    const store = useNotificationStore()
    await store.connect()
    expect(FakeSocket.opened).toHaveLength(0)
    await store.connect()
    expect(FakeSocket.opened).toHaveLength(1)
  })

  it('puts a new notification first, unread, and skips what it cannot read', async () => {
    const { store, socket } = await connected()
    store.notifications = [note('1', true)]
    const { message, event, tutorial_id, created_at } = note('2')
    socket.onmessage?.({ data: JSON.stringify({ message, event, tutorial_id, created_at }) })
    expect(store.notifications[0]).toEqual({ ...note('2'), id: expect.any(String) })
    expect(store.unreadCount).toBe(1)

    socket.onmessage?.({ data: 'not JSON' })
    expect(store.notifications).toHaveLength(2)

    socket.onmessage?.({ data: '{"message":"Only this"}' })
    expect(store.notifications[0]).toMatchObject({
      message: 'Only this',
      event: '',
      tutorial_id: null,
      created_at: expect.stringMatching(/^\d{4}-\d\d-\d\dT/),
    })
  })

  it('closes when asked', async () => {
    const { store, socket } = await connected()
    store.disconnect()
    expect(socket.close).toHaveBeenCalledOnce()
    store.disconnect() // nothing open
    await store.connect()
    expect(FakeSocket.opened).toHaveLength(2)
  })

  it('checks the session when the server says it has ended', async () => {
    const refresh = vi.spyOn(useAuthStore(), 'refresh').mockRejectedValue(new Error('401'))
    const { store, socket } = await connected()
    socket.onclose?.({ code: 1000 })
    expect(refresh).not.toHaveBeenCalled()
    await store.connect()
    FakeSocket.opened[1].onclose?.({ code: CLOSE_SESSION_ENDED })
    await flushPromises()
    expect(refresh).toHaveBeenCalledOnce()
  })
})
