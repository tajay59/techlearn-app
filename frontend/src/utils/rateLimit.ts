import type { AxiosInstance } from 'axios'

// Kong's rate limits answer 429 with `{"message": ...}` and no `detail`, so
// pages that show `detail` fell back to their own words ("Registration
// failed"). These answers get a `detail` that says to wait, and for how long
// (Kong's Retry-After, in seconds). A 429 from a service keeps its own `detail`
// and isn't marked: sign-in still words an account lock as a failed sign-in
// (APD FLOW-12).

export function rateLimitDetail(retryAfter: unknown): string {
  const seconds = Number(retryAfter)
  if (retryAfter == null || retryAfter === '' || !Number.isFinite(seconds) || seconds <= 0) {
    return 'Too many attempts. Wait a minute, then try again.'
  }
  if (seconds <= 1) return 'Too many attempts. Wait a second, then try again.'
  if (seconds < 60) return `Too many attempts. Wait ${Math.ceil(seconds)} seconds, then try again.`
  const minutes = Math.ceil(seconds / 60)
  return `Too many attempts. Wait ${minutes === 1 ? 'a minute' : `${minutes} minutes`}, then try again.`
}

/** Whether the gateway's rate limit turned the request away. */
export function isGatewayRateLimit(err: unknown): boolean {
  return (err as { gatewayRateLimit?: boolean })?.gatewayRateLimit === true
}

const withDetail = new WeakSet<AxiosInstance>()

/** Fill in `detail` on 429 answers that have none. Safe to call twice. */
export function addRateLimitDetail(instance: AxiosInstance): void {
  if (withDetail.has(instance)) return
  withDetail.add(instance)
  instance.interceptors.response.use(
    (res) => res,
    (error) => {
      const res = error?.response
      if (res?.status === 429) {
        const data = res.data && typeof res.data === 'object' ? res.data : {}
        if (data.detail == null) {
          res.data = { ...data, detail: rateLimitDetail(res.headers?.['retry-after']) }
          error.gatewayRateLimit = true
        }
      }
      return Promise.reject(error)
    },
  )
}
