/** Every error answer is a problem (docs/api/README.md, section 5.2): `type`
 *  says what kind, and `detail` is a sentence for the reader. */
export interface ApiProblem {
  type: string
  title: string
  status: number
  detail: string
  instance?: string
  request_id?: string
  /** validation-failed: every field that is wrong */
  errors?: { pointer?: string; parameter?: string; detail: string }[]
  /** already-exists: the field whose value is taken */
  field?: string
  [extension: string]: unknown
}

/** The problem in a refused request's answer. Undefined when there is none, as
 *  when the server can't be reached or a proxy answers with a page. */
export function apiProblem(err: unknown): ApiProblem | undefined {
  const data = (err as { response?: { data?: unknown } })?.response?.data
  const problem = data as Partial<ApiProblem> | null | undefined
  return typeof problem?.type === 'string' && typeof problem.detail === 'string'
    ? (problem as ApiProblem)
    : undefined
}

/** What went wrong, such as `edited-meanwhile`: act on this, not on the text. */
export function problemKind(err: unknown): string | undefined {
  return apiProblem(err)?.type.split('/').pop()
}

/** The server's own words for a refused request, or undefined. */
export function apiErrorMessage(err: unknown): string | undefined {
  return apiProblem(err)?.detail
}

/** Too many requests from this address; not an account that is locked, which
 *  sign-in words as a failed sign-in (APD FLOW-12). */
export function isRateLimit(err: unknown): boolean {
  return problemKind(err) === 'rate-limited'
}

/** The same for an upload, which XMLHttpRequest sends: its answer's text. */
export function uploadErrorMessage(text: string): string | undefined {
  try {
    return apiErrorMessage({ response: { data: JSON.parse(text) } })
  } catch {
    return undefined
  }
}
