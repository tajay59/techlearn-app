import axios, { AxiosError, type AxiosResponse, type InternalAxiosRequestConfig } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import api from './useApi'
import { useAuthStore } from '@/stores/auth'

// The server: answers by path with [status, body], and records each request.
type Answer = [status: number, data?: unknown]
let answer: (path: string, authorization?: string) => Answer
let requests: string[]

async function server(config: InternalAxiosRequestConfig): Promise<AxiosResponse> {
  const path = (config.baseURL ?? '') + (config.url ?? '')
  requests.push(path)
  await Promise.resolve()
  const [status, data] = answer(path, config.headers.Authorization as string | undefined)
  const response = { status, data, statusText: '', headers: {}, config } as AxiosResponse
  if (status >= 400) throw new AxiosError(`status ${status}`, undefined, config, null, response)
  return response
}

const REFRESH = '/api/v1/auth/refresh'
const LOGOUT = '/api/v1/auth/logout'
const count = (path: string) => requests.filter((p) => p === path).length

const saved = [api.defaults.adapter, axios.defaults.adapter]
beforeEach(() => {
  setActivePinia(createPinia())
  requests = []
  api.defaults.adapter = server
  axios.defaults.adapter = server // the auth store calls axios itself
})
afterEach(() => {
  [api.defaults.adapter, axios.defaults.adapter] = saved
})

describe('the api client', () => {
  it('sends the access token once there is one', async () => {
    const seen: (string | undefined)[] = []
    answer = (_, authorization) => { seen.push(authorization); return [200] }
    await api.get('/tutorials')
    useAuthStore().accessToken = 'abc'
    await api.get('/tutorials')
    expect(seen).toEqual([undefined, 'Bearer abc'])
  })

  it('refreshes once and retries with the new token on a 401', async () => {
    useAuthStore().accessToken = 'old'
    answer = (path, authorization) => {
      if (path === REFRESH) return [200, { access_token: 'new' }]
      return authorization === 'Bearer new' ? [200, 'the page'] : [401]
    }
    expect((await api.get('/tutorials/1')).data).toBe('the page')
    expect(requests).toEqual(['/api/v1/tutorials/1', REFRESH, '/api/v1/tutorials/1'])
  })

  it('refreshes once for several requests refused together', async () => {
    useAuthStore().accessToken = 'old'
    answer = (path, authorization) => {
      if (path === REFRESH) return [200, { access_token: 'new' }]
      return authorization === 'Bearer new' ? [200, path] : [401]
    }
    const pages = await Promise.all([api.get('/a'), api.get('/b'), api.get('/c')])
    expect(pages.map((r) => r.data)).toEqual(['/api/v1/a', '/api/v1/b', '/api/v1/c'])
    expect(count(REFRESH)).toBe(1)
  })

  it('does not loop when the retry is refused too', async () => {
    answer = (path) => (path === REFRESH ? [200, { access_token: 'new' }] : [401])
    await expect(api.get('/tutorials/1')).rejects.toMatchObject({ response: { status: 401 } })
    expect(count(REFRESH)).toBe(1)
    expect(count('/api/v1/tutorials/1')).toBe(2)
  })

  it('signs out when the refresh is refused', async () => {
    const auth = useAuthStore()
    auth.accessToken = 'old'
    answer = (path) => (path === LOGOUT ? [204] : [401])
    await expect(api.get('/tutorials/1')).rejects.toMatchObject({ response: { status: 401 } })
    await vi.waitFor(() => expect(auth.accessToken).toBeNull())
    expect(count(REFRESH)).toBe(1)
    expect(count(LOGOUT)).toBe(1)
  })

  // Known bug: requests that wait for a refresh are never answered when it is
  // refused. Once fixed, this fails: change it.fails to it. A module of its own,
  // because the requests stay in the client's queue.
  it.fails('refuses the waiting requests too when the refresh is refused', async () => {
    vi.resetModules()
    const { default: fresh } = await import('./useApi')
    fresh.defaults.adapter = server
    answer = (path) => (path === LOGOUT ? [204] : [401])
    const all = Promise.allSettled([fresh.get('/a'), fresh.get('/b')])
    const late = new Promise((resolve) => { setTimeout(resolve, 200, 'still waiting') })
    expect(await Promise.race([all, late])).not.toBe('still waiting')
  })

  it.each([403, 404, 500])('passes a %i on without a refresh', async (status) => {
    answer = () => [status]
    await expect(api.get('/tutorials/1')).rejects.toMatchObject({ response: { status } })
    expect(count(REFRESH)).toBe(0)
  })
})
