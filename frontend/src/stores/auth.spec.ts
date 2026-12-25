import axios, { AxiosError, type AxiosResponse, type InternalAxiosRequestConfig } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { User } from '@/types/user'
import { useAuthStore } from './auth'

// The server: answers by path (without /api/v1/auth/) with [status, body, headers],
// or 'offline', and records each request.
type Answer = [status: number, data?: unknown, headers?: Record<string, string>] | 'offline'
let answers: Record<string, Answer>
let requests: { path: string; data: unknown; authorization?: unknown }[]

const ANN = { id: 'u1', username: 'ann', role: 'editor' } as User
const token = (name: string, expires_in = 900) => ({ access_token: name, expires_in })
const paths = () => requests.map(r => r.path)

async function server(config: InternalAxiosRequestConfig): Promise<AxiosResponse> {
  const path = (config.url ?? '').replace('/api/v1/auth/', '')
  const { data, headers: sent } = config
  requests.push({
    path,
    data: typeof data === 'string' ? JSON.parse(data) : data,
    authorization: sent.Authorization,
  })
  await Promise.resolve()
  const answer = answers[path] ?? [404]
  if (answer === 'offline') throw new AxiosError('Network Error', 'ERR_NETWORK', config)
  const [status, body, headers = {}] = answer
  const response = { status, data: body, statusText: '', headers, config } as AxiosResponse
  if (status >= 400) throw new AxiosError(`status ${status}`, undefined, config, null, response)
  return response
}

const adapter = axios.defaults.adapter
beforeEach(() => {
  setActivePinia(createPinia())
  localStorage.clear()
  requests = []
  answers = { me: [200, ANN], refresh: [200, token('renewed')], logout: [204] }
  axios.defaults.adapter = server
})
afterEach(() => {
  axios.defaults.adapter = adapter
  document.cookie = 'tl_signed_in=; max-age=0'
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

describe('signing in', () => {
  it('with a password keeps the token and who it is', async () => {
    answers.login = [200, token('abc')]
    const auth = useAuthStore()
    expect(auth.isAuthenticated).toBe(false)
    expect(await auth.login('ann@example.com', 'a password')).toBeNull()
    expect(auth).toMatchObject({ accessToken: 'abc', user: ANN, isAuthenticated: true })
    const form = requests[0].data as FormData
    expect([form.get('username'), form.get('password')]).toEqual(['ann@example.com', 'a password'])
    expect(requests[1]).toMatchObject({ path: 'me', authorization: 'Bearer abc' })
  })

  it('stops at the second step, with nobody signed in yet', async () => {
    const step = { second_step: 'code', challenge: 'c1', expires_in: 300 }
    answers.login = [200, step]
    answers['login/code'] = [200, token('abc')]
    const auth = useAuthStore()
    expect(await auth.login('ann@example.com', 'a password')).toEqual(step)
    expect(auth.isAuthenticated).toBe(false)
    expect(paths()).toEqual(['login'])

    await auth.finishWithCode('c1', '123456')
    expect(requests[1].data).toEqual({ challenge: 'c1', code: '123456' })
    expect(auth).toMatchObject({ accessToken: 'abc', user: ANN })
  })

  it('shows the recovery codes of a new setup even if the rest fails', async () => {
    answers['login/setup'] = [200, { ...token('abc'), recovery_codes: ['one', 'two'] }]
    answers.me = [500]
    const auth = useAuthStore()
    expect(await auth.finishWithSetup('c1', '123456')).toEqual(['one', 'two'])
    expect(auth.accessToken).toBe('abc')
  })

  it.each([
    ['Ann Lee', 'Ann Lee'],
    [undefined, null],
  ])('with an invitation, for the name %j', async (name, sent) => {
    answers['invite/accept'] = [200, token('abc')]
    const auth = useAuthStore()
    expect(await auth.acceptInvite('invite-1', 'a password', name)).toBeNull()
    expect(requests[0].data).toEqual({
      token: 'invite-1',
      password: 'a password',
      full_name: sent,
    })
    expect(auth.user).toEqual(ANN)
  })

  it('passes on a refusal', async () => {
    const auth = useAuthStore()
    for (const status of [401, 429]) {
      answers.login = [status, { type: 'about:blank', status, detail: 'No.' }]
      await expect(auth.login('a', 'b')).rejects.toMatchObject({
        response: { status, data: { detail: 'No.' } },
      })
    }
    expect(auth.isAuthenticated).toBe(false)
  })
})

describe('roles', () => {
  it('match only the role of the person signed in', () => {
    const auth = useAuthStore()
    expect(auth.role).toBeNull()
    expect(auth.hasRole('editor')).toBe(false)
    auth.user = ANN
    expect(auth.hasRole('admin', 'editor')).toBe(true)
    expect(auth.hasRole('admin')).toBe(false)
  })
})

describe('the access token', () => {
  it('is renewed once for everyone who asks at the same time', async () => {
    const auth = useAuthStore()
    await Promise.all([auth.refresh(), auth.refresh()])
    expect(paths()).toEqual(['refresh'])
    expect(auth.accessToken).toBe('renewed')
    await auth.refresh()
    expect(paths()).toEqual(['refresh', 'refresh'])
  })

  it('is renewed in turn with the other tabs, where the browser can', async () => {
    const request = vi.fn((_name: string, fn: () => Promise<unknown>) => fn())
    vi.stubGlobal('navigator', { locks: { request } })
    await useAuthStore().refresh()
    expect(request).toHaveBeenCalledExactlyOnceWith('tl_refresh', expect.any(Function))
    expect(paths()).toEqual(['refresh'])
  })

  it('is renewed when it is about to expire, not before', async () => {
    vi.useFakeTimers({ toFake: ['Date'] })
    const auth = useAuthStore()
    expect(await auth.freshToken()).toBeNull() // signed out: nothing to renew
    await auth.signedIn(token('abc', 900))
    vi.advanceTimersByTime(869_000)
    expect(await auth.freshToken()).toBe('abc')
    vi.advanceTimersByTime(2_000)
    expect(await auth.freshToken()).toBe('renewed')
    expect(paths()).toEqual(['me', 'refresh'])
  })

  it('is given as it is when it cannot be renewed now', async () => {
    answers.refresh = 'offline'
    const auth = useAuthStore()
    await auth.signedIn(token('abc', 10))
    expect(await auth.freshToken()).toBe('abc')
    expect(auth.user).toEqual(ANN)
  })

  it('is gone, with the person, when the session has ended', async () => {
    answers.refresh = [401]
    const auth = useAuthStore()
    await auth.signedIn(token('abc'))
    await expect(auth.refresh()).rejects.toMatchObject({ response: { status: 401 } })
    expect(auth).toMatchObject({ accessToken: null, user: null })
    expect(auth.mayHaveSession()).toBe(false)
  })

  it.each<[string, Answer]>([
    ['offline', 'offline'],
    ['while the server restarts', [503]],
  ])('stays, and the session, %s', async (_, answer) => {
    answers.refresh = answer
    const auth = useAuthStore()
    await auth.signedIn(token('abc'))
    await expect(auth.refresh()).rejects.toThrow()
    expect(auth).toMatchObject({ accessToken: 'abc', user: ANN })
    expect(auth.mayHaveSession()).toBe(true)
  })

  it('is needed to ask who it is', async () => {
    await useAuthStore().fetchMe()
    expect(requests).toEqual([])
  })
})

describe('at the start of a visit', () => {
  it('the session is restored, once', async () => {
    const auth = useAuthStore()
    await Promise.all([auth.init(), auth.init()])
    expect(paths()).toEqual(['refresh', 'me'])
    expect(auth).toMatchObject({ accessToken: 'renewed', user: ANN, initialized: true })
  })

  it('a visitor without a session is asked about once, not on every visit', async () => {
    answers.refresh = [401]
    const auth = useAuthStore()
    await auth.init()
    expect(auth.isAuthenticated).toBe(false)
    setActivePinia(createPinia()) // the next visit
    await useAuthStore().init()
    expect(paths()).toEqual(['refresh'])

    document.cookie = 'tl_signed_in=1' // signed in since
    setActivePinia(createPinia())
    await useAuthStore().init()
    expect(paths()).toEqual(['refresh', 'refresh'])
  })

  it('an unreachable server leaves the visitor signed out, and asks again next time', async () => {
    answers.refresh = 'offline'
    const auth = useAuthStore()
    await auth.init()
    expect(auth.isAuthenticated).toBe(false)
    expect(auth.mayHaveSession()).toBe(true)
  })

  it('works where the browser blocks storage', async () => {
    vi.stubGlobal('localStorage', {
      getItem: () => {
        throw new Error('blocked')
      },
      setItem: () => {
        throw new Error('blocked')
      },
    })
    answers.refresh = [401]
    const auth = useAuthStore()
    await auth.init()
    expect(paths()).toEqual(['refresh'])
    expect(auth.mayHaveSession()).toBe(true)
  })
})

describe('signing out', () => {
  it('forgets the person, also when the server cannot be told', async () => {
    const auth = useAuthStore()
    await auth.signedIn(token('abc'))
    await auth.logout()
    expect(auth).toMatchObject({ accessToken: null, user: null })

    answers.logout = 'offline'
    await auth.signedIn(token('abc'))
    await expect(auth.logout()).rejects.toThrow()
    expect(auth).toMatchObject({ accessToken: null, user: null })
  })

  it('everywhere happens only if the server did it', async () => {
    answers['logout-all'] = [500]
    const auth = useAuthStore()
    await auth.signedIn(token('abc'))
    await expect(auth.logoutEverywhere()).rejects.toThrow()
    expect(auth.accessToken).toBe('abc')

    answers['logout-all'] = [204]
    await auth.logoutEverywhere()
    expect(requests[requests.length - 1]).toMatchObject({
      path: 'logout-all',
      authorization: 'Bearer abc',
    })
    expect(auth).toMatchObject({ accessToken: null, user: null })
  })
})

describe('restoring the session', () => {
  it('asks once, and every caller waits for that answer', async () => {
    const auth = useAuthStore()
    await Promise.all([auth.init(), auth.init()])
    expect(paths()).toEqual(['refresh', 'me'])
    expect(auth.user).toEqual(ANN)
  })
})
