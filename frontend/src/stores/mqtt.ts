import { defineStore } from 'pinia'
import { ref } from 'vue'
import api from '@/composables/useApi'
import { useAuthStore } from '@/stores/auth'
import { CLOSE_SESSION_ENDED } from '@/utils/socketCodes'

interface MqttMessage {
  broker_id: string
  topic: string
  value: string
  ts: string | null
  cached?: boolean
}

type ConnStatus = 'connecting' | 'open' | 'closed' | 'error'
type TopicKey = string // `${broker_id}:${topic}`

const MAX_RETRIES = 5
const MAX_BACKOFF_MS = 30_000
// The server refused this topic (Security model SD-2): readers who aren't
// signed in, and students, may read only the topics published tutorials use.
const CLOSE_NOT_ALLOWED = 4003

/** A single-use ticket that lets authors, editors and admins read any topic,
 *  as the builder and review need; nothing for everyone else. */
async function readerTicket(): Promise<string | null> {
  if (!useAuthStore().hasRole('author', 'editor', 'admin')) return null
  try {
    const res = await api.post<{ ticket: string }>('/notifications/ws-ticket')
    return res.data.ticket
  } catch {
    return null // read as everyone else does
  }
}

export const useMqttStore = defineStore('mqtt', () => {
  const topicData = ref<Map<TopicKey, MqttMessage>>(new Map())
  const connections = ref<Map<TopicKey, WebSocket>>(new Map())
  const status = ref<Map<TopicKey, ConnStatus>>(new Map())
  const refCounts = ref<Map<TopicKey, number>>(new Map())
  const retries = ref<Map<TopicKey, number>>(new Map())
  const retryTimers = ref<Map<TopicKey, ReturnType<typeof setTimeout>>>(new Map())
  // Keys currently being intentionally closed (unsubscribe) — skip reconnect
  const closingKeys = ref<Set<TopicKey>>(new Set())
  // Keys waiting for a ticket before their socket opens
  const opening = new Set<TopicKey>()

  function _key(brokerId: string, topic: string): TopicKey {
    return `${brokerId}:${topic}`
  }

  function getLatest(brokerId: string, topic: string): MqttMessage | undefined {
    return topicData.value.get(_key(brokerId, topic))
  }

  function getStatus(brokerId: string, topic: string): ConnStatus {
    return status.value.get(_key(brokerId, topic)) ?? 'closed'
  }

  function isExhausted(brokerId: string, topic: string): boolean {
    const key = _key(brokerId, topic)
    return (retries.value.get(key) ?? 0) >= MAX_RETRIES && status.value.get(key) === 'error'
  }

  function _cancelRetry(key: TopicKey) {
    const t = retryTimers.value.get(key)
    if (t !== undefined) {
      clearTimeout(t)
      retryTimers.value.delete(key)
    }
  }

  async function _openSocket(brokerId: string, topic: string) {
    const key = _key(brokerId, topic)
    // Don't open if already open/connecting
    const existing = connections.value.get(key)
    if (
      existing &&
      (existing.readyState === WebSocket.OPEN || existing.readyState === WebSocket.CONNECTING)
    )
      return
    if (opening.has(key)) return

    status.value.set(key, 'connecting')
    opening.add(key)
    let ticket: string | null
    try {
      ticket = await readerTicket()
    } finally {
      opening.delete(key)
    }
    // Unsubscribed while the ticket was fetched.
    if ((refCounts.value.get(key) ?? 0) <= 0) {
      status.value.set(key, 'closed')
      return
    }

    const proto = location.protocol === 'https:' ? 'wss' : 'ws'
    const url =
      `${proto}://${location.host}/ws/mqtt?broker_id=${encodeURIComponent(brokerId)}&topic=${encodeURIComponent(topic)}` +
      (ticket ? `&ticket=${encodeURIComponent(ticket)}` : '')
    const ws = new WebSocket(url)

    ws.onopen = () => {
      status.value.set(key, 'open')
      retries.value.set(key, 0) // reset on successful connect
    }

    ws.onmessage = event => {
      try {
        const msg = JSON.parse(event.data) as MqttMessage
        topicData.value.set(key, msg)
      } catch {
        /* malformed frame — ignore */
      }
    }

    ws.onerror = () => {
      status.value.set(key, 'error')
    }

    ws.onclose = event => {
      connections.value.delete(key)

      // Not allowed: retrying won't change that.
      if (event.code === CLOSE_NOT_ALLOWED) {
        retries.value.set(key, MAX_RETRIES)
        status.value.set(key, 'error')
        return
      }

      // The session ended (signed out elsewhere, a new role): the refresh
      // finds out, and the reconnect below goes on as an anonymous reader.
      if (event.code === CLOSE_SESSION_ENDED)
        void useAuthStore()
          .refresh()
          .catch(() => {})

      // Intentional close (unsubscribe) — do not reconnect
      if (closingKeys.value.has(key)) {
        closingKeys.value.delete(key)
        status.value.set(key, 'closed')
        return
      }

      // No subscribers left — do not reconnect
      if ((refCounts.value.get(key) ?? 0) <= 0) {
        status.value.set(key, 'closed')
        return
      }

      const attempt = retries.value.get(key) ?? 0
      if (attempt < MAX_RETRIES) {
        status.value.set(key, 'connecting')
        const delay = Math.min(1000 * 2 ** attempt, MAX_BACKOFF_MS)
        const timer = setTimeout(() => {
          retries.value.set(key, attempt + 1)
          _openSocket(brokerId, topic)
        }, delay)
        retryTimers.value.set(key, timer)
      } else {
        status.value.set(key, 'error') // exhausted — show retry button
      }
    }

    connections.value.set(key, ws)
  }

  function subscribe(brokerId: string, topic: string) {
    const key = _key(brokerId, topic)
    const count = refCounts.value.get(key) ?? 0
    refCounts.value.set(key, count + 1)
    if (count === 0) {
      // First subscriber — open the connection
      retries.value.set(key, 0)
      _openSocket(brokerId, topic)
    }
  }

  function unsubscribe(brokerId: string, topic: string) {
    const key = _key(brokerId, topic)
    const count = Math.max(0, (refCounts.value.get(key) ?? 1) - 1)
    refCounts.value.set(key, count)
    if (count > 0) return // other subscribers still active

    // Last subscriber gone — cancel retries and close
    _cancelRetry(key)
    const ws = connections.value.get(key)
    if (ws) {
      closingKeys.value.add(key)
      ws.close()
    } else {
      status.value.set(key, 'closed')
    }
  }

  function reconnect(brokerId: string, topic: string) {
    const key = _key(brokerId, topic)
    _cancelRetry(key)
    retries.value.set(key, 0)
    _openSocket(brokerId, topic)
  }

  function unsubscribeAll() {
    retryTimers.value.forEach(t => clearTimeout(t))
    retryTimers.value.clear()
    connections.value.forEach(ws => ws.close())
    connections.value.clear()
    status.value.clear()
    refCounts.value.clear()
    retries.value.clear()
    closingKeys.value.clear()
  }

  return {
    topicData,
    status,
    getLatest,
    getStatus,
    getExhausted: isExhausted,
    subscribe,
    unsubscribe,
    reconnect,
    unsubscribeAll,
  }
})
