// Colour values for Vuetify components, from the theme (plugins/vuetifyTheme.ts).
// The app builds Vuetify without its colour classes, so a colour *name* such as
// color="success" styles nothing; a colour value is applied as a style.

import { useTheme } from 'vuetify'

/** A colour value Vuetify applies as a style rather than as a class. */
const CSS_COLOUR = /^(#|(?:rgb|hsl)a?\(|var\(--)/i

/** Names authors and blocks use for the status colours. */
const ALIASES: Record<string, string> = { danger: 'error' }

/**
 * Returns a resolver that turns a colour name ('primary', 'success', 'danger')
 * into the theme's colour value, and passes colour values (#hex, rgb(),
 * var(--token)) through. A name the theme doesn't have, such as Vuetify's
 * 'grey-lighten-2', gives the fallback.
 */
export function useThemeColour() {
  const theme = useTheme()
  function pick(name: string | null | undefined): string | undefined {
    if (!name) return undefined
    if (CSS_COLOUR.test(name)) return name
    const value = theme.current.value.colors[ALIASES[name] ?? name]
    return typeof value === 'string' ? value : undefined
  }
  return (name: string | null | undefined, fallback = 'primary'): string | undefined =>
    pick(name) ?? pick(fallback)
}
