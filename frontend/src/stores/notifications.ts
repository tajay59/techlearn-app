import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '@/composables/useApi'
import type { Page } from '@/utils/paging'
import { useAuthStore } from '@/stores/auth'
import { CLOSE_SESSION_ENDED } from '@/utils/socketCodes'

export interface AppNotification {
  id: string
  message: string
  event: string
  tutorial_id: string | null
  read: boolean
  created_at: string
}

export const useNotificationStore = defineStore('notifications', () => {
  const notifications = ref<AppNotification[]>([])
  const unreadCount = computed(() => notifications.value.filter(n => !n.read).length)

  let ws: WebSocket | null = null

  async function load() {
    try {
      const res = await api.get<Page<AppNotification>>('/notifications', {
        params: { per_page: 50 },
      })
      notifications.value = Array.isArray(res.data?.data) ? res.data.data : []
    } catch {
      /* ignore */
    }
  }

  let connecting = false

  // The socket URL carries a single-use ticket that expires in 30 seconds,
  // never the access token, so no token ends up in access logs (TAD RISK-12).
  async function connect() {
    if (connecting || (ws && ws.readyState < 2)) return // already open or connecting
    connecting = true
    let ticket: string
    try {
      const res = await api.post<{ ticket: string }>('/notifications/ws-ticket')
      ticket = res.data.ticket
    } catch {
      return // signed out or offline; the next sign-in connects again
    } finally {
      connecting = false
    }
    const proto = location.protocol === 'https:' ? 'wss' : 'ws'
    const wsUrl = `${proto}://${location.host}/ws/notifications?ticket=${encodeURIComponent(ticket)}`
    ws = new WebSocket(wsUrl)

    ws.onmessage = event => {
      try {
        const payload = JSON.parse(event.data) as AppNotification & { type?: string }
        // Prepend so newest is first
        notifications.value.unshift({
          id: crypto.randomUUID(), // WS-delivered notifications don't have a DB id yet
          message: payload.message,
          event: payload.event ?? '',
          tutorial_id: payload.tutorial_id ?? null,
          read: false,
          created_at: payload.created_at ?? new Date().toISOString(),
        })
      } catch {
        /* malformed */
      }
    }

    ws.onerror = () => {
      ws = null
    }
    ws.onclose = event => {
      ws = null
      // The session ended elsewhere: the refresh finds out and signs out here
      if (event.code === CLOSE_SESSION_ENDED)
        void useAuthStore()
          .refresh()
          .catch(() => {})
    }
  }

  function disconnect() {
    ws?.close()
    ws = null
  }

  async function markRead(id: string) {
    const n = notifications.value.find(n => n.id === id)
    if (n) n.read = true
    try {
      await api.put(`/notifications/${id}/read`)
    } catch {
      /* ignore */
    }
  }

  async function markAllRead() {
    notifications.value.forEach(n => {
      n.read = true
    })
    try {
      await api.put('/notifications/read-all')
    } catch {
      /* ignore */
    }
  }

  return { notifications, unreadCount, load, connect, disconnect, markRead, markAllRead }
})
