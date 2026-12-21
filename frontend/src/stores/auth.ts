import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import axios from 'axios'
import type { User, Role } from '@/types/user'
import { addRateLimitDetail } from '@/utils/rateLimit'

// Sign-in and the other calls here use axios itself, not the api instance
addRateLimitDetail(axios)

// auth-svc sets the readable cookie tl_signed_in with the session cookie and
// removes it on sign-out. Without it there is no session to restore, so a
// signed-out visit doesn't ask /auth/refresh (and log a 401). A session from
// before that cookie existed is checked until the server answers 401 once; a
// network error or a restarting server doesn't count.
const CHECKED = 'tl_session_checked'
function mayHaveSession(): boolean {
  if (document.cookie.split('; ').includes('tl_signed_in=1')) return true
  try { return !localStorage.getItem(CHECKED) } catch { return true }
}
function noSession() {
  try { localStorage.setItem(CHECKED, '1') } catch { /* storage blocked */ }
}

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const accessToken = ref<string | null>(null)
  const initialized = ref(false)

  const isAuthenticated = computed(() => accessToken.value !== null)
  const role = computed<Role | null>(() => user.value?.role ?? null)

  function hasRole(...roles: Role[]): boolean {
    return role.value !== null && roles.includes(role.value)
  }

  async function login(email: string, password: string): Promise<void> {
    const form = new FormData()
    form.append('username', email)
    form.append('password', password)

    const res = await axios.post('/api/v1/auth/login', form, { withCredentials: true })
    accessToken.value = res.data.access_token
    await fetchMe()
  }

  /** Accepts an invitation: sets the password and signs in (PRD ACC-8). */
  async function acceptInvite(token: string, password: string, fullName?: string): Promise<void> {
    const res = await axios.post(
      '/api/v1/auth/invite/accept',
      { token, password, full_name: fullName || null },
      { withCredentials: true },
    )
    accessToken.value = res.data.access_token
    await fetchMe()
  }

  async function refresh(): Promise<void> {
    const res = await axios.post('/api/v1/auth/refresh', {}, { withCredentials: true })
    accessToken.value = res.data.access_token
  }

  async function fetchMe(): Promise<void> {
    if (!accessToken.value) return
    const res = await axios.get('/api/v1/auth/me', {
      headers: { Authorization: `Bearer ${accessToken.value}` },
      withCredentials: true,
    })
    user.value = res.data
  }

  async function init(): Promise<void> {
    if (initialized.value) return
    initialized.value = true
    if (!mayHaveSession()) return
    try {
      await refresh()
      await fetchMe()
    } catch (err: any) {
      // No valid refresh token — user is logged out, that's fine
      if (err?.response?.status === 401) noSession()
    }
  }

  async function logout(): Promise<void> {
    try {
      await axios.post('/api/v1/auth/logout', {}, { withCredentials: true })
    } finally {
      user.value = null
      accessToken.value = null
    }
  }

  return { user, accessToken, isAuthenticated, initialized, role, hasRole, login, acceptInvite, refresh, fetchMe, init, logout }
})
