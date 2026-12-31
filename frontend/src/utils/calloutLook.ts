// The four kinds of callout and note. Each has a status colour of its own, which
// the word in the header repeats, so colour is never the only signal.

export interface CalloutLook {
  /** The dot, and an accent bar if the author asked for one. */
  accent: string
  /** The header strip of a callout. */
  tint: string
}

const LOOKS: Record<string, CalloutLook> = {
  note: { accent: 'var(--st-info)', tint: 'var(--st-info-tint)' },
  tip: { accent: 'var(--st-success)', tint: 'var(--st-success-tint)' },
  warning: { accent: 'var(--st-warning)', tint: 'var(--st-warning-tint)' },
  important: { accent: 'var(--st-danger)', tint: 'var(--st-danger-tint)' },
}

export function calloutLook(variant?: string): CalloutLook {
  const own = variant && Object.prototype.hasOwnProperty.call(LOOKS, variant)
  return own ? LOOKS[variant] : LOOKS.note
}
