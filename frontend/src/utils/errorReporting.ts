// Error reports from the browser to Sentry, with personal data removed first
// (TRD OPS-2, PRD PLT-4). main.ts loads this file only when the image was built
// with VITE_SENTRY_DSN. Errors only, no performance traces. The same rules as
// the services' error_reporting.py: no user, cookies, request bodies or query
// strings (the password-reset page has the e-mail address in its address), no
// component props, sensitive-looking keys blanked, e-mail addresses and
// "token=…"-style secrets masked in text.
import * as Sentry from '@sentry/vue'
import type { Breadcrumb, ErrorEvent } from '@sentry/vue'
import type { App } from 'vue'

const EMAIL = /[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}/g
const SENSITIVE_KEY = new RegExp(
  'pass|secret|token|ticket|api_?key|private_?key|(?<!status_)code|otp|authori[sz]ation|cookie|session' +
    '|e-?mail|phone|username|(?:full|first|last|display)_?name|^name$|address|^ip$|ip_?addr',
  'i',
)
const REMOVED = '[removed]'
// "token=…", "password: …" and "Bearer …" inside a message or a log line
const SECRET_IN_TEXT =
  /\b(pass(?:word)?|secret|token|api_?key|otp|code|session(?:_id)?)(["']?\s*[:=]\s*["']?)[^\s"'&,;}]+/gi
const BEARER = /\bBearer\s+[A-Za-z0-9._~+/-]+=*/g

function stripQuery(url: unknown): unknown {
  return typeof url === 'string' ? url.replace(/[?#].*$/, '') : url
}

function scrub(value: unknown, keys: boolean): unknown {
  if (typeof value === 'string') {
    return value
      .replace(EMAIL, '[email]')
      .replace(SECRET_IN_TEXT, `$1$2${REMOVED}`)
      .replace(BEARER, `Bearer ${REMOVED}`)
  }
  if (Array.isArray(value)) return value.map(v => scrub(v, keys))
  if (value && typeof value === 'object') {
    return Object.fromEntries(
      Object.entries(value).map(([k, v]) => [
        k,
        keys && SENSITIVE_KEY.test(k) ? REMOVED : scrub(v, keys),
      ]),
    )
  }
  return value
}

export function scrubBreadcrumb(crumb: Breadcrumb): Breadcrumb {
  if (crumb.data) {
    const data = scrub(crumb.data, true) as Record<string, unknown>
    for (const field of ['url', 'from', 'to'])
      if (field in data) data[field] = stripQuery(data[field])
    crumb.data = data
  }
  if (crumb.message) crumb.message = scrub(crumb.message, false) as string
  return crumb
}

export function scrubEvent(event: ErrorEvent): ErrorEvent {
  delete event.user
  if (event.request) {
    delete event.request.cookies
    delete event.request.data
    delete event.request.query_string
    event.request.url = stripQuery(event.request.url) as string | undefined
    const ua = event.request.headers?.['User-Agent']
    event.request.headers = ua ? { 'User-Agent': ua } : {}
  }
  if (event.extra) event.extra = scrub(event.extra, true) as typeof event.extra
  if (event.tags) event.tags = scrub(event.tags, true) as typeof event.tags
  event.breadcrumbs = event.breadcrumbs?.map(scrubBreadcrumb)
  return scrub(event, false) as ErrorEvent
}

export function startErrorReporting(app: App, dsn: string): void {
  Sentry.init({
    app,
    dsn,
    environment: import.meta.env.PROD ? 'production' : 'development',
    // What the SDK collects by itself: no user, cookies, headers, bodies or
    // query parameters. scrubEvent checks again.
    dataCollection: {
      userInfo: false,
      cookies: false,
      httpHeaders: false,
      httpBodies: [],
      urlQueryParams: false,
    },
    attachProps: false,
    tracesSampleRate: 0,
    beforeSend: scrubEvent,
    beforeBreadcrumb: scrubBreadcrumb,
  })
}
