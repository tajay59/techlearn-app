// Colour values for Vuetify components, from the theme (plugins/vuetifyTheme.ts).
// The app builds Vuetify without its colour classes, so a colour *name* such as
// color="success" styles nothing; a colour value is applied as a style.

import { useTheme } from 'vuetify'
import { isCssColour, vuetifyColour } from '@/utils/cssColour'

/** Names authors and blocks use for the status colours. */
const ALIASES: Record<string, string> = { danger: 'error' }

/**
 * Returns a resolver that turns a theme colour name ('primary', 'success',
 * 'danger') into the theme's colour value, and passes any other CSS colour
 * through as the author typed it: hex, rgb(), oklch(), var(--token), and names
 * such as 'red' or 'transparent' (as their hex value, which Vuetify applies as
 * a style). Anything else, such as Vuetify's palette name 'grey-lighten-2',
 * gives the fallback.
 */
export function useThemeColour() {
  const theme = useTheme()
  function pick(name: string | null | undefined): string | undefined {
    const value = name?.trim()
    if (!value) return undefined
    const key = value.toLowerCase()
    const themed = theme.current.value.colors[ALIASES[key] ?? key]
    if (typeof themed === 'string') return themed
    return isCssColour(value) ? vuetifyColour(value) : undefined
  }
  return (name: string | null | undefined, fallback = 'primary'): string | undefined =>
    pick(name) ?? pick(fallback)
}
