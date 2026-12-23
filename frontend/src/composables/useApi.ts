import axios, { type AxiosInstance, type AxiosRequestConfig } from 'axios'
import { useAuthStore } from '@/stores/auth'

const api: AxiosInstance = axios.create({
  baseURL: '/api/v1',
  withCredentials: true, // send refresh_token cookie automatically
})

// Attach the access token on every request, a new one if it is about to
// expire (it lasts 15 minutes)
api.interceptors.request.use(async config => {
  const token = await useAuthStore().freshToken()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// On 401: get a new access token once and repeat the request. If the session
// is over, the store signs out; if the server can't be reached, it doesn't.
api.interceptors.response.use(
  res => res,
  async error => {
    const original = error.config as (AxiosRequestConfig & { _retry?: boolean }) | undefined
    const auth = useAuthStore()

    if (error.response?.status === 401 && original && !original._retry && auth.mayHaveSession()) {
      original._retry = true
      try {
        await auth.refresh() // shared by every request that failed meanwhile
      } catch {
        return Promise.reject(error)
      }
      return api(original)
    }

    return Promise.reject(error)
  },
)

export default api
