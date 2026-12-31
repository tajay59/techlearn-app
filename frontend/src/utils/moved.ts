/** The list with the item at `from` one place up or down; the same list at its ends. */
export function moved<T>(list: T[], from: number, by: -1 | 1): T[] {
  const to = from + by
  if (!(from in list) || !(to in list)) return list
  const out = [...list]
  ;[out[from], out[to]] = [out[to], out[from]]
  return out
}
