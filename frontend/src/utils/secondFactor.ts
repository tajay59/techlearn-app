/** A code as it is sent: people type "123 456" and "ABCDE-FGHJK". */
export function normaliseCode(text: string): string {
  return text.replace(/[\s-]/g, '').toUpperCase()
}

/** What is wrong with an app code before it is sent, or ''. */
export function appCodeProblem(text: string): string {
  return /^\d{6}$/.test(normaliseCode(text)) ? '' : 'Enter the 6 digits your app shows.'
}

/** What is wrong with a recovery code before it is sent, or ''. */
export function recoveryCodeProblem(text: string): string {
  return /^[0-9A-Z]{10}$/.test(normaliseCode(text))
    ? ''
    : 'A recovery code has 10 letters and digits.'
}

/** The server's own words for a refused request, or the given ones. */
export function errorText(err: unknown, otherwise: string): string {
  const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail
  return typeof detail === 'string' ? detail : otherwise
}
