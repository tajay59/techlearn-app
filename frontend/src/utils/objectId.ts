// IDs taken from the page's address go into request addresses, so only a
// MongoDB ObjectId (24 hex digits) is let through. Anything else, such as
// `../<id>/approve` or `%2F`, would send the request to another address
// (Security model TH-65).
const OBJECT_ID = /^[0-9a-fA-F]{24}$/

/** The value if it is an ObjectId, otherwise undefined. */
export function objectId(value: unknown): string | undefined {
  return typeof value === 'string' && OBJECT_ID.test(value) ? value : undefined
}
