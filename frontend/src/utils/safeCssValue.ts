// Safe CSS custom property values — strip anything that could break out of the value context
export function safeCssValue(v: string | null | undefined): string | undefined {
  if (!v) return undefined
  return v.replace(/[;{}()]/g, '').trim() || undefined
}
