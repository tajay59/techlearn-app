// Colour values for Vuetify components, from the theme (plugins/vuetifyTheme.ts).
// Vuetify styles theme names (color="success") with its theme classes, but not
// its palette names (grey-lighten-2), which the app doesn't build. Colours that
// authors type can be either, so blocks resolve them here to a value, which
// Vuetify applies as a style.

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
    // Own keys only: 'constructor' or '__proto__' must not find Object.prototype
    const themeName = Object.prototype.hasOwnProperty.call(ALIASES, key) ? ALIASES[key] : key
    const colours = theme.current.value.colors
    const themed = Object.prototype.hasOwnProperty.call(colours, themeName)
      ? colours[themeName]
      : undefined
    if (typeof themed === 'string') return themed
    return isCssColour(value) ? vuetifyColour(value) : undefined
  }
  return (name: string | null | undefined, fallback = 'primary'): string | undefined =>
    pick(name) ?? pick(fallback)
}
