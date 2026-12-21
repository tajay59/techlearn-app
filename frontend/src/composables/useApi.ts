import axios, { type AxiosInstance, type AxiosRequestConfig } from 'axios'
import { useAuthStore } from '@/stores/auth'
import { addRateLimitDetail } from '@/utils/rateLimit'

const api: AxiosInstance = axios.create({
  baseURL: '/api/v1',
  withCredentials: true, // send refresh_token cookie automatically
})

// Attach access token from authStore on every request
api.interceptors.request.use((config) => {
  const auth = useAuthStore()
  if (auth.accessToken) {
    config.headers.Authorization = `Bearer ${auth.accessToken}`
  }
  return config
})

// A rate limit's 429 says how long to wait (utils/rateLimit.ts)
addRateLimitDetail(api)

// On 401: attempt silent refresh, retry once, then logout
let isRefreshing = false
let queue: Array<() => void> = []

api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config as AxiosRequestConfig & { _retry?: boolean }

    if (error.response?.status === 401 && !original._retry) {
      if (isRefreshing) {
        return new Promise<void>((resolve) => {
          queue.push(resolve)
        }).then(() => api(original))
      }

      original._retry = true
      isRefreshing = true

      try {
        const auth = useAuthStore()
        await auth.refresh()
        queue.forEach((cb) => cb())
        queue = []
        return api(original)
      } catch {
        const auth = useAuthStore()
        auth.logout()
        return Promise.reject(error)
      } finally {
        isRefreshing = false
      }
    }

    return Promise.reject(error)
  },
)

export default api
