// Small formatting helpers shared by the series page, card and bar.

/** 300 → "5 h", 95 → "1 h 35 min", 45 → "45 min". */
export function formatMinutes(total: number | null | undefined): string {
  if (!total || total <= 0) return ''
  const h = Math.floor(total / 60)
  const m = total % 60
  if (!h) return `${m} min`
  return m ? `${h} h ${m} min` : `${h} h`
}

export function partsLabel(n: number): string {
  return n === 1 ? '1 part' : `${n} parts`
}
