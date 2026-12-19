import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import axios from 'axios'
import type { User, Role } from '@/types/user'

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
    try {
      await refresh()
      await fetchMe()
    } catch {
      // No valid refresh token — user is logged out, that's fine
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
