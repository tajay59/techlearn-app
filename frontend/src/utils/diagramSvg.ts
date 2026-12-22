// The SVG that Mermaid draws from an author's diagram source, cleaned before
// it goes into the page with v-html (Security model TH-14).
//
// Mermaid 13 no longer runs DOMPurify itself, and it turns Markdown links,
// <a> tags and `click … href` in the source into real SVG links. So the SVG is
// cleaned here: DOMPurify's SVG profile with no foreignObject (it could carry
// HTML), and every link must be https: or on this site, like links anywhere
// else in a tutorial (safeUrl.ts, TH-61). Images, which an author could point
// at another site to see who reads the page, are removed, and so is anything
// else that would fetch from another site: an href on any other element that
// isn't a #fragment in the SVG, and url(), image-set() and @import in its CSS.
//
// It fails closed: where DOMPurify can't work, or anything throws, there is
// no SVG, and the viewer shows the diagram's source instead.
import DOMPurify from 'dompurify'
import { safeLink } from './safeUrl'

const XLINK = 'http://www.w3.org/1999/xlink'

/** CSS that fetches nothing: url() only for a #fragment, no image-set() or @import. */
export function cssWithoutFetches(css: string): string {
  return (
    css
      // Escapes could spell url( or @import without those letters.
      .replace(/\\[0-9a-f]{1,6}\s?|\\[^\n]/gi, '')
      .replace(/@import[^;]*;?/gi, '')
      .replace(/image-set\([^)]*\)/gi, 'none')
      .replace(/url\(\s*(?!['"]?\s*#)[^)]*\)/gi, 'none')
  )
}

// An instance of its own, so these hooks don't touch Markdown's sanitising.
let purifier: ReturnType<typeof DOMPurify> | null = null

function getPurifier(): ReturnType<typeof DOMPurify> | null {
  if (purifier) return purifier
  const p = DOMPurify(window)
  if (!p.isSupported) return null
  p.addHook('afterSanitizeAttributes', node => {
    const link = node.nodeName.toLowerCase() === 'a'
    // A link: https: or this site. Anything else (gradients, patterns,
    // textPath, use): only a #fragment of the SVG itself.
    const keep = (value: string) =>
      link ? safeLink(value) : value.trim().startsWith('#') ? value : undefined
    for (const name of ['href', 'xlink:href']) {
      const value = node.getAttribute(name)
      if (value === null) continue
      const safe = keep(value)
      if (safe) node.setAttribute(name, safe)
      else node.removeAttribute(name)
    }
    if (node.hasAttributeNS(XLINK, 'href') && !keep(node.getAttributeNS(XLINK, 'href') ?? '')) {
      node.removeAttributeNS(XLINK, 'href')
    }
    const style = node.getAttribute('style')
    if (style !== null) node.setAttribute('style', cssWithoutFetches(style))
  })
  p.addHook('afterSanitizeElements', node => {
    if (node.nodeName.toLowerCase() === 'style' && node.textContent) {
      node.textContent = cssWithoutFetches(node.textContent)
    }
  })
  purifier = p
  return p
}

/** The diagram's SVG, cleaned; null when it can't be cleaned. */
export function cleanDiagramSvg(svg: string): string | null {
  try {
    const p = getPurifier()
    if (!p) return null
    return p.sanitize(svg, {
      USE_PROFILES: { svg: true, svgFilters: true },
      FORBID_TAGS: ['foreignObject', 'image', 'img', 'feImage', 'script'],
    })
  } catch {
    return null
  }
}
