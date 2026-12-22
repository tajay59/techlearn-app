// Addresses that authors type into blocks (Security model TH-61).
//
// A link may only be https: or on this site (/path, #anchor): a javascript:,
// data: or vbscript: address would run in the session of whoever opens or
// clicks it. A video is framed only from YouTube's no-cookie player or
// Vimeo's player.
//
// The page-tree check on save applies the same rules
// (services/tutorial-svc/models/addresses.py); keep the two in step. This copy
// guards pages saved before that check, and the builder's warnings.

// Characters browsers strip or skip inside an address (control characters,
// spaces, DEL), so "java\tscript:" still runs; and backslashes, which browsers
// read as slashes ("/\evil.example" is another site).
// eslint-disable-next-line no-control-regex
const UNSAFE_CHARS = /[\x00-\x20\x7f\\]/

const YOUTUBE_HOSTS = new Set([
  'youtube.com',
  'www.youtube.com',
  'm.youtube.com',
  'youtube-nocookie.com',
  'www.youtube-nocookie.com',
])
const VIMEO_HOSTS = new Set(['vimeo.com', 'www.vimeo.com', 'player.vimeo.com'])

/** An absolute https: address with a host. */
export function isHttps(value: string): boolean {
  if (UNSAFE_CHARS.test(value) || !/^https:\/\//i.test(value)) return false
  try {
    const url = new URL(value)
    return url.protocol === 'https:' && url.hostname !== ''
  } catch {
    return false
  }
}

/** https:, or this site's own /path or #anchor. */
export function isSafeLink(value: string): boolean {
  if (UNSAFE_CHARS.test(value)) return false
  if (value.startsWith('#')) return true
  if (value.startsWith('/')) return !value.startsWith('//')
  return isHttps(value)
}

/** https:, or this site's own /path: a file to fetch or download (an #anchor isn't one). */
export function isSafeFile(value: string): boolean {
  return !value.startsWith('#') && isSafeLink(value)
}

/** The address, trimmed, if it is a safe file address; otherwise undefined. */
export function safeFile(value: unknown): string | undefined {
  if (typeof value !== 'string') return undefined
  const v = value.trim()
  return v && isSafeFile(v) ? v : undefined
}

/** The address, trimmed, if it is a safe link; otherwise undefined. */
export function safeLink(value: unknown): string | undefined {
  if (typeof value !== 'string') return undefined
  const v = value.trim()
  return v && isSafeLink(v) ? v : undefined
}

/** The player address to frame for a YouTube or Vimeo link; otherwise undefined. */
export function videoEmbed(value: unknown): string | undefined {
  if (typeof value !== 'string') return undefined
  const v = value.trim()
  if (!v || UNSAFE_CHARS.test(v)) return undefined
  let url: URL
  try {
    url = new URL(v)
  } catch {
    return undefined
  }
  if (url.protocol !== 'https:' && url.protocol !== 'http:') return undefined
  const host = url.hostname.toLowerCase()
  const query = url.searchParams

  if (host === 'youtu.be' || YOUTUBE_HOSTS.has(host)) {
    let id: string
    if (host === 'youtu.be') id = url.pathname.replace(/^\/+/, '').split('/')[0] ?? ''
    else if (url.pathname === '/watch') id = query.get('v') ?? ''
    else id = /^\/(?:embed|shorts|live|v)\/([^/?#]+)/.exec(url.pathname)?.[1] ?? ''
    if (!/^[A-Za-z0-9_-]{11}$/.test(id)) return undefined
    const start = /^(\d+)s?$/.exec(query.get('start') || query.get('t') || '')?.[1]
    return `https://www.youtube-nocookie.com/embed/${id}` + (start ? `?start=${start}` : '')
  }

  if (VIMEO_HOSTS.has(host)) {
    const m = /^\/(?:video\/)?(\d+)(?:\/([0-9a-f]+))?\/?$/.exec(url.pathname)
    if (!m) return undefined
    const hash = m[2] || query.get('h') || ''
    return (
      `https://player.vimeo.com/video/${m[1]}` +
      (hash && /^[0-9a-f]+$/.test(hash) ? `?h=${hash}` : '')
    )
  }

  return undefined
}
