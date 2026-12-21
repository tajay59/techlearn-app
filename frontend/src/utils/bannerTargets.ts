// What a home-page banner slide points at. The home page leaves out a slide
// whose tutorial isn't published or whose part the shop doesn't list, and the
// banner editor warns about it; both read the slide the same way here.

interface SlideLink {
  href?: string | null
  tag?: string | null
}

const SLUG = /^[a-z0-9]+(-[a-z0-9]+)*$/

/** The tutorial a slide names: by its address (/tutorial/x, /learn/x), else by
 *  its tag when the link is the tutorial list. Other links name none. */
export function slideTutorialSlug(b: SlideLink): string | null {
  const m = /^\/(?:tutorial|learn)\/([a-z0-9-]+)\/?$/.exec(b.href ?? '')
  if (m) return m[1]
  if (b.href && b.href !== '/learn' && !b.href.startsWith('/learn?')) return null
  return SLUG.test(b.tag ?? '') ? b.tag! : null
}

/** The part a product slide names: the link's ?sku=, else its tag. */
export function slideSku(b: SlideLink): string {
  const fromLink = /[?&]sku=([^&#]+)/.exec(b.href ?? '')?.[1]
  return decodeURIComponent(fromLink ?? b.tag ?? '')
}

/** The words on a slide's button, which say where it goes. */
export function slideButton(kind: 'tutorial' | 'product', namesOne: boolean): string {
  if (kind === 'product') return 'See it in the shop'
  return namesOne ? 'Read the tutorial' : 'Browse the tutorials'
}

/** Picture focus: which part stays in view when the frame crops it. */
export const MEDIA_POSITIONS = [
  { value: 'top', label: 'Top' },
  { value: 'center', label: 'Centre' },
  { value: 'bottom', label: 'Bottom' },
] as const
