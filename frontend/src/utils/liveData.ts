// Reading and showing the numbers in MQTT messages, for the live-data blocks.

/** When a message was sent, in milliseconds; null without one. */
export function sentAt(msg?: { ts: string | null }): number | null {
  const at = msg?.ts ? new Date(msg.ts).getTime() : NaN
  return Number.isFinite(at) ? at : null
}

/** The number in a message: the whole payload, or one key of a JSON payload. */
export function readNumber(raw: string, valueKey?: string): number | null {
  let value: unknown = raw
  if (valueKey) {
    try {
      value = JSON.parse(raw)?.[valueKey]
    } catch {
      return null
    }
  }
  const n = parseFloat(String(value))
  return Number.isFinite(n) ? n : null
}

/**
 * A number with only the digits it needs: up to three decimals, or three
 * significant digits below 1, so a small reading never shows as 0.
 */
export function formatPlain(n: number, unit = ''): string {
  const size = Math.abs(n)
  const text =
    size > 0 && size < 1e-6
      ? n.toExponential(2)
      : n.toLocaleString(
          undefined,
          size > 0 && size < 1 ? { maximumSignificantDigits: 3 } : { maximumFractionDigits: 3 },
        )
  return withUnit(text, unit)
}

function withUnit(text: string, unit: unknown): string {
  const suffix = String(unit ?? '').trim()
  return suffix ? `${text} ${suffix}` : text
}

/** A number in the reader's locale, with a space before its unit (72.4 °C). */
export function formatReading(n: number, decimals = 1, unit = ''): string {
  const digits = Math.min(20, Math.max(0, Math.trunc(Number(decimals)) || 0))
  const text = n.toLocaleString(undefined, {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  })
  return withUnit(text, unit)
}
