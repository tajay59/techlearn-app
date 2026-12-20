// Pictures uploaded to TechLearn (/media/<id>) also come in narrower copies
// (asset-svc IMAGE_WIDTHS), so a phone needn't download the full-size one.

/**
 * The `sizes` of the home page's banner picture: full width below md (960 px),
 * then beside the text, about half the window, at most 760 px.
 */
export const BANNER_SIZES = '(min-width: 1280px) 760px, (min-width: 960px) 52vw, 100vw'

/** A srcset for an uploaded picture, or undefined for any other address. */
export function mediaSrcset(url: string): string | undefined {
  if (!/^\/media\/[\w-]+$/.test(url)) return undefined
  return `${url}?variant=w640 640w, ${url}?variant=w960 960w, ${url} 1920w`
}
