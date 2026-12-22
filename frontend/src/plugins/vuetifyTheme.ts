// Vuetify's theme colours, taken from the design tokens in assets/main.css
// (design brief 5.3, DC-12 and DC-16) instead of the md3 blueprint's purple.
//
// The app builds Vuetify without its colour classes (theme.utilities in
// extras.ts, $color-pack in styles/settings.scss), so color="success" adds a
// class that nothing styles. Components that colour Vuetify parts pass a
// colour value instead, through composables/useThemeColour.ts.
//
// Nothing here imports Vuetify: extras.ts loads it only for the pages that need it.

/** Theme colour → the token it comes from. */
const TOKENS = {
  primary: '--brand-primary',
  success: '--st-success',
  warning: '--st-warning',
  error: '--st-danger',
  info: '--st-info',
} as const

/** Vuetify turns theme colours into r,g,b triples, so only hex is accepted. */
const HEX = /^#(?:[0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})$/i

/**
 * The tokens' current values, read from <html>. A value Vuetify couldn't parse
 * (an admin's brand colour that isn't hex, say) is left out, so Vuetify keeps
 * its own and still loads.
 */
export function tokenColours(root: HTMLElement = document.documentElement): Record<string, string> {
  const style = getComputedStyle(root)
  const colours: Record<string, string> = {}
  for (const [key, token] of Object.entries(TOKENS)) {
    const value = style.getPropertyValue(token).trim()
    if (HEX.test(value)) colours[key] = value
  }
  return colours
}
