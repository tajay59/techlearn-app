// Code and styles that only some pages need, loaded when one of them opens.
// The list pages (home, Learn, Search, shop) don't use Vuetify: on a slow phone it
// would hold up the first paint or compete with the page's own code and pictures.

import { watch, type App } from 'vue'
import type { RouteLocationNormalized } from 'vue-router'
import { tokenChanges } from '@/utils/cssColour'
import { aliases, symbols } from './vuetifyIcons'
import { componentDefaults, themeColours } from './vuetifyTheme'

/** Pages that don't need Vuetify. */
const LIST_PAGES = new Set(['/', '/learn', '/search', '/shop', '/[...path]'])

let vuetify: Promise<void> | null = null

/** Forgets a failed load (a dropped connection, say), so the next page tries again. */
function retryable<T>(load: Promise<T>, forget: () => void): Promise<T> {
  return load.catch(err => {
    forget()
    throw err
  })
}

function loadVuetify(app: App) {
  return (vuetify ??= retryable(
    (async () => {
      const [{ createVuetify }, { md3 }] = await Promise.all([
        import('vuetify'),
        import('vuetify/blueprints'),
        import('./vuetifyStyles'),
      ])
      const colours = themeColours()
      const v = createVuetify({
        blueprint: md3,
        defaults: componentDefaults,
        icons: { defaultSet: 'symbols', aliases, sets: { symbols } },
        theme: {
          // Not 'system': the pages aren't ready for the dark theme yet
          defaultTheme: 'light',
          // The theme's colour classes (bg-primary, text-error, border-success …),
          // so color="primary" and type="warning" style something. They sit in
          // @layer vuetify-utilities, below Tailwind's utilities, and no Tailwind
          // class has these names. Palette names (grey-lighten-2 …) stay unstyled:
          // $color-pack is off in styles/settings.scss; use a token instead.
          utilities: true,
          themes: {
            light: { dark: false, colors: colours.light },
            dark: { dark: true, colors: colours.dark },
          },
        },
        display: {
          mobileBreakpoint: 'md',
          thresholds: { xs: 0, sm: 600, md: 960, lg: 1280, xl: 1920, xxl: 2560 },
        },
      })
      app.use(v)
      // The site's theme may arrive after Vuetify, or an admin change it
      watch(tokenChanges, () => {
        for (const [mode, now] of Object.entries(themeColours()))
          Object.assign(v.theme.themes.value[mode].colors, now)
      })
    })(),
    () => {
      vuetify = null
    },
  ))
}

/** Loads what the page being opened needs, before it is set up. */
export async function loadExtrasFor(app: App, to: RouteLocationNormalized) {
  if (LIST_PAGES.has(String(to.name ?? ''))) return
  // Fetch the page's own code at the same time as the library, not after it
  const pages: Promise<unknown>[] = []
  for (const record of to.matched) {
    const page = record.components?.default
    if (typeof page === 'function') pages.push((page as () => Promise<unknown>)().catch(() => {}))
  }
  // Vuetify must be installed before a page that uses it is set up
  await loadVuetify(app)
}
