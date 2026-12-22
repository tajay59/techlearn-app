// Series IDs and addresses in request URLs (Security model TH-65).
//
// The series pages take an ID or address from the page's own URL, and the
// editor used to take later ones from the server's reply. Put in a request
// URL as they are, a value with "../" in it sent the request, with the
// reader's token, to another API route: a crafted link to the editor could
// turn an editor's "Push live" into a push-live of another tutorial. A value
// that isn't a plain series ID or address is not sent at all, as in
// blockId.ts: encoding alone would leave it to every proxy on the way not to
// decode "%2F".

const OBJECT_ID = /^[0-9a-fA-F]{24}$/
const SLUG = /^[A-Za-z0-9_-]{1,100}$/

/** The ID if it is a MongoDB ObjectId (series, version or tutorial), else undefined. */
export function objectId(value: unknown): string | undefined {
  return typeof value === 'string' && OBJECT_ID.test(value) ? value : undefined
}

/** The address if it is a plain slug, else undefined. */
export function seriesSlug(value: unknown): string | undefined {
  return typeof value === 'string' && SLUG.test(value) ? value : undefined
}

export type SeriesAction =
  | 'content' | 'versions' | 'preview'
  | 'submit' | 'request-changes' | 'approve' | 'publish' | 'unpublish' | 'archive' | 'push-live'

/**
 * `/series/<id>` or `/series/<id>/<action>`; undefined if the ID could change
 * the address, and then nothing should be sent.
 */
export function seriesUrl(id: unknown, action?: SeriesAction): string | undefined {
  const sid = objectId(id)
  if (!sid) return undefined
  return action ? `/series/${sid}/${action}` : `/series/${sid}`
}
