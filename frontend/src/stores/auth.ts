import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import axios from 'axios'
import { idbForgetSaved } from '@/composables/useBuilderIDB'
import type { User, Role } from '@/types/user'
import type { SecondStep } from '@/types/secondFactor'

// auth-svc sets the readable cookie tl_signed_in with the session cookie and
// removes it on sign-out. Without it there is no session to restore, so a
// signed-out visit doesn't ask /auth/refresh (and log a 401). A session from
// before that cookie existed is checked until the server answers 401 once; a
// network error or a restarting server doesn't count.
const CHECKED = 'tl_session_checked'
function mayHaveSession(): boolean {
  if (document.cookie.split('; ').includes('tl_signed_in=1')) return true
  try {
    return !localStorage.getItem(CHECKED)
  } catch {
    return true
  }
}
function noSession() {
  try {
    localStorage.setItem(CHECKED, '1')
  } catch {
    /* storage blocked */
  }
}

// Tabs share the refresh cookie, so they take turns: a tab that waited sends
// the cookie the other one has just been given. Without the lock (an older
// browser, plain HTTP) the server gives both the same new token.
function takeTurns<T>(fn: () => Promise<T>): Promise<T> {
  return navigator.locks ? (navigator.locks.request('tl_refresh', fn) as Promise<T>) : fn()
}

// A token this close to its end may expire on the way to the server
const RENEW_BEFORE_MS = 30_000

interface TokenAnswer {
  access_token: string
  expires_in: number
}

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const accessToken = ref<string | null>(null)
  const initialized = ref(false)
  let expiresAt = 0 // by this device's clock
  let refreshing: Promise<void> | null = null // one refresh at a time
  let starting: Promise<void> | null = null // the first check for a session

  const isAuthenticated = computed(() => accessToken.value !== null)
  const role = computed<Role | null>(() => user.value?.role ?? null)

  function hasRole(...roles: Role[]): boolean {
    return role.value !== null && roles.includes(role.value)
  }

  function setToken(answer: TokenAnswer) {
    accessToken.value = answer.access_token
    expiresAt = Date.now() + answer.expires_in * 1000
  }

  /** Signed out on this page; says nothing to the server. */
  function clear() {
    user.value = null
    accessToken.value = null
    expiresAt = 0
  }

  /** Signs in, or returns the second step that must follow (ADR-0031). */
  async function login(email: string, password: string): Promise<SecondStep | null> {
    const form = new FormData()
    form.append('username', email)
    form.append('password', password)

    const res = await axios.post('/api/v1/auth/login', form, { withCredentials: true })
    return passwordAccepted(res.data)
  }

  async function passwordAccepted(answer: TokenAnswer | SecondStep): Promise<SecondStep | null> {
    if ('second_step' in answer) return answer
    await signedIn(answer)
    return null
  }

  /** The second step: a code from the app, or a recovery code. */
  async function finishWithCode(challenge: string, code: string): Promise<void> {
    const res = await axios.post(
      '/api/v1/auth/login/code',
      { challenge, code },
      { withCredentials: true },
    )
    await signedIn(res.data)
  }

  /** The second step for someone who sets up the app now. Returns the recovery codes. */
  async function finishWithSetup(challenge: string, code: string): Promise<string[]> {
    const res = await axios.post(
      '/api/v1/auth/login/setup',
      { challenge, code },
      { withCredentials: true },
    )
    // The codes are shown only once: a failing /auth/me must not lose them.
    await signedIn(res.data).catch(() => {})
    return res.data.recovery_codes
  }

  /** The answer of a sign-in, sign-up or accepted invitation. */
  async function signedIn(answer: TokenAnswer): Promise<void> {
    setToken(answer)
    await fetchMe()
  }

  /** Accepts an invitation: sets the password and signs in (PRD ACC-8), or
   *  returns the second step that must follow. */
  async function acceptInvite(
    token: string,
    password: string,
    fullName?: string,
  ): Promise<SecondStep | null> {
    const res = await axios.post(
      '/api/v1/auth/invite/accept',
      { token, password, full_name: fullName || null },
      { withCredentials: true },
    )
    return passwordAccepted(res.data)
  }

  /** Gets a new access token. A 401 means the session is over: signs out here.
   *  Any other failure (offline, a restarting server) leaves things as they are. */
  function refresh(): Promise<void> {
    refreshing ??= takeTurns(() =>
      axios.post('/api/v1/auth/refresh', {}, { withCredentials: true }),
    )
      .then(res => setToken(res.data))
      .catch(err => {
        if (err?.response?.status === 401) {
          clear()
          noSession()
        }
        throw err
      })
      .finally(() => {
        refreshing = null
      })
    return refreshing
  }

  /** The access token, renewed first if it is about to expire. For requests
   *  that don't go through `api`, which can't be repeated after a 401. */
  async function freshToken(): Promise<string | null> {
    if (accessToken.value && expiresAt && Date.now() > expiresAt - RENEW_BEFORE_MS) {
      try {
        await refresh()
      } catch {
        /* the request itself will tell */
      }
    }
    return accessToken.value
  }

  async function fetchMe(): Promise<void> {
    if (!accessToken.value) return
    const res = await axios.get('/api/v1/auth/me', {
      headers: { Authorization: `Bearer ${accessToken.value}` },
      withCredentials: true,
    })
    user.value = res.data
  }

  /** Restores the session, once: every caller waits for the same answer. */
  function init(): Promise<void> {
    starting ??= restore()
    return starting
  }

  async function restore(): Promise<void> {
    initialized.value = true
    if (!mayHaveSession()) return
    try {
      await refresh()
      await fetchMe()
    } catch {
      /* no session, or the server can't be reached: signed out */
    }
  }

  async function logout(): Promise<void> {
    try {
      await axios.post('/api/v1/auth/logout', {}, { withCredentials: true })
    } finally {
      clear()
      void idbForgetSaved().catch(() => {}) // the next person may use this browser
    }
  }

  /** Ends every session of this account, on every device. Throws if the server
   *  didn't do it; then nothing changed. */
  async function logoutEverywhere(): Promise<void> {
    await axios.post(
      '/api/v1/auth/logout-all',
      {},
      {
        headers: { Authorization: `Bearer ${await freshToken()}` },
        withCredentials: true,
      },
    )
    clear()
    void idbForgetSaved().catch(() => {})
  }

  return {
    user,
    accessToken,
    isAuthenticated,
    initialized,
    role,
    hasRole,
    mayHaveSession,
    login,
    finishWithCode,
    finishWithSetup,
    signedIn,
    acceptInvite,
    refresh,
    freshToken,
    fetchMe,
    init,
    logout,
    logoutEverywhere,
  }
})
