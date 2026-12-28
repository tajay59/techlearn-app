/** The line numbers in an author's "3, 7-9", as far as the code has them. */
export function highlightLines(value: unknown, code: unknown): number[] {
  if (!value) return []
  const count = String(code ?? '').split('\n').length
  // +1 where a range starts, -1 after its end: the work doesn't grow with the
  // size of the ranges.
  const steps = new Array<number>(count + 2).fill(0)
  for (const part of Array.isArray(value) ? value : String(value).split(',')) {
    const m = /^(\d+)(?:-(\d+))?$/.exec(String(part).trim())
    if (!m) continue
    const start = Math.max(1, Number(m[1]))
    const end = Math.min(count, Number(m[2] ?? m[1]))
    if (start > end) continue
    steps[start]++
    steps[end + 1]--
  }
  const lines: number[] = []
  let open = 0
  for (let line = 1; line <= count; line++) {
    open += steps[line]
    if (open) lines.push(line)
  }
  return lines
}
