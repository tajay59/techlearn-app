// Vuetify's two themes and the look of its components, taken from the design
// tokens in assets/main.css (design brief 5.3; DC-12, DC-16) instead of the md3
// blueprint's purple, pills and lifted cards.
//
// The theme's colour classes are on (theme.utilities in extras.ts), so a theme
// name such as color="success" takes these colours. Vuetify's palette names
// (grey-lighten-2 …) are not built ($color-pack in styles/settings.scss) and
// style nothing. Colours that authors type go through
// composables/useThemeColour.ts, which also handles palette names.
//
// Nothing here imports Vuetify: extras.ts loads it only for the pages that need it.

/** Theme colour → the token it comes from. */
const TOKENS = {
  primary: '--brand-primary',
  'on-primary': '--brand-on',
  secondary: '--b-muted',
  background: '--b-surface',
  'on-background': '--b-ink',
  surface: '--b-card',
  'on-surface': '--b-ink',
  'surface-variant': '--b-ink-2', // tooltips and snackbars: the page's colours swapped
  'on-surface-variant': '--b-card',
  success: '--st-success',
  warning: '--st-warning',
  error: '--st-danger',
  info: '--st-info',
} as const

/** Vuetify turns theme colours into r,g,b triples, so only hex is accepted. */
const HEX = /^#(?:[0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})$/i

/**
 * The tokens' current values where `element` is. A value Vuetify couldn't parse
 * is left out, so Vuetify keeps its own and still loads.
 */
export function tokenColours(
  element: HTMLElement = document.documentElement,
): Record<string, string> {
  const style = getComputedStyle(element)
  const colours: Record<string, string> = {}
  for (const [key, token] of Object.entries(TOKENS)) {
    const value = style.getPropertyValue(token).trim()
    if (HEX.test(value)) colours[key] = value
  }
  return colours
}

/**
 * The colours of both themes. The page is in one mode at a time, so the other
 * mode's values are read from an empty element that is in it.
 */
export function themeColours(): Record<'light' | 'dark', Record<string, string>> {
  const probe = document.createElement('div')
  probe.hidden = true
  document.documentElement.append(probe)
  const light = tokenColours(probe)
  probe.dataset.theme = 'dark'
  const dark = tokenColours(probe)
  probe.remove()
  return { light, dark }
}

const field = { variant: 'outlined', density: 'comfortable', rounded: 'brand' }
const floating = { VCard: { rounded: 'brand', elevation: 3, border: false } }

/**
 * TechLearn's own look for Vuetify's components, on top of the md3 blueprint.
 * `rounded: 'brand'` gives the class rounded-brand (styles/tailwind.css), so the
 * corners follow the admin's radius.
 */
export const componentDefaults = {
  VBtn: { variant: 'flat', rounded: 'brand' },
  VBtnGroup: { rounded: 'brand' },
  VCard: { rounded: 'brand', elevation: 0, border: true },
  VAlert: { rounded: 'brand' },
  VExpansionPanels: { rounded: 'brand' },
  VTextField: field,
  VSelect: field,
  VTextarea: field,
  VAutocomplete: field,
  VCombobox: field,
  VNumberInput: field,
  VFileInput: field,
  VCheckbox: { color: 'primary' },
  VChip: { variant: 'tonal', size: 'small', rounded: 'chip' },
  // What floats over the page has a shadow instead of a border (3.6)
  VDialog: floating,
  VMenu: { ...floating, VList: { rounded: 'brand', elevation: 3 } },
}
