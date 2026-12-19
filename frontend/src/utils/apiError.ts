/** The server's own words for a refused request, or undefined: `detail` is a
 *  text, or FastAPI's list of field errors. */
export function apiErrorMessage(err: any): string | undefined {
  const detail = err?.response?.data?.detail
  if (typeof detail === 'string') return detail
  const msg = Array.isArray(detail) ? detail[0]?.msg : undefined
  return typeof msg === 'string' ? msg.replace(/^Value error, /, '') : undefined
}
