// Code and styles that only some pages need, loaded when one of them opens.
// The list pages (home, Learn, Search, shop) use none of them and the account
// pages only PrimeVue: on a slow phone the rest would hold up the first paint
// or compete with the page's own code and pictures.

import { shallowRef, watch, type App, type Component } from 'vue'
import type { RouteLocationNormalized } from 'vue-router'
import { useThemeStore } from '@/stores/theme'
import { tokenColours } from './vuetifyTheme'

/** Pages that need none of Vuetify, the icon font and PrimeVue. */
const LIST_PAGES = new Set(['/', '/learn', '/search', '/shop', '/[...path]'])
/** Pages that need Vuetify and its icon font (the tutorial blocks) but not PrimeVue. */
const READING_PAGES = new Set(['/tutorial/[slug]'])
/** Account pages: PrimeVue's text inputs and toasts, but neither Vuetify nor the icon font. */
const ACCOUNT_PAGES = new Set(['/login', '/register', '/forgot-password', '/reset-password'])

/** What shows PrimeVue's messages (toasts), for the app shell. It loads with
 *  PrimeVue, before the page is set up: a message that nothing shows yet is lost. */
export const messages = shallowRef<Component | null>(null)

let icons: Promise<unknown> | null = null
let vuetify: Promise<void> | null = null
let primeVue: Promise<void> | null = null

/** Forgets a failed load (a dropped connection, say), so the next page tries again. */
function retryable<T>(load: Promise<T>, forget: () => void): Promise<T> {
  return load.catch(err => {
    forget()
    throw err
  })
}

function loadIconFont() {
  return (icons ??= retryable(import('@mdi/font/css/materialdesignicons.css'), () => {
    icons = null
  }))
}

function loadVuetify(app: App) {
  return (vuetify ??= retryable(
    (async () => {
      const [{ createVuetify }, { md3 }] = await Promise.all([
        import('vuetify'),
        import('vuetify/blueprints'),
        import('./vuetifyStyles'),
      ])
      const v = createVuetify({
        blueprint: md3,
        theme: {
          defaultTheme: 'light',
          // The theme's colour classes (bg-primary, text-error, border-success …),
          // so color="primary" and type="warning" style something. They sit in
          // @layer vuetify-utilities, below Tailwind's utilities, and no Tailwind
          // class has these names. Palette names (grey-lighten-2 …) stay unstyled:
          // $color-pack is off in styles/settings.scss; use a token instead.
          utilities: true,
          themes: { light: { colors: tokenColours() } },
        },
        display: {
          mobileBreakpoint: 'md',
          thresholds: { xs: 0, sm: 600, md: 960, lg: 1280, xl: 1920, xxl: 2560 },
        },
      })
      app.use(v)
      // The site's theme may arrive after Vuetify: follow its brand colour.
      const themeStore = useThemeStore()
      watch(
        () => themeStore.theme,
        () => {
          Object.assign(v.theme.themes.value.light.colors, tokenColours())
        },
      )
    })(),
    () => {
      vuetify = null
    },
  ))
}

function loadPrimeVue(app: App) {
  return (primeVue ??= retryable(
    (async () => {
      const [
        { default: PrimeVue },
        { default: Aura },
        { default: ToastService },
        { default: ConfirmationService },
        { default: Toast },
      ] = await Promise.all([
        import('primevue/config'),
        import('@primevue/themes/aura'),
        import('primevue/toastservice'),
        import('primevue/confirmationservice'),
        import('primevue/toast'),
        import('primeicons/primeicons.css'),
      ])
      app.use(PrimeVue, {
        theme: { preset: Aura, options: { darkModeSelector: '.dark', cssLayer: false } },
      })
      app.use(ToastService)
      app.use(ConfirmationService)
      messages.value = Toast
    })(),
    () => {
      primeVue = null
    },
  ))
}

/** Loads what the page being opened needs, before it is set up. */
export async function loadExtrasFor(app: App, to: RouteLocationNormalized) {
  const name = String(to.name ?? '')
  if (LIST_PAGES.has(name)) return
  const account = ACCOUNT_PAGES.has(name)
  // Fetch the page's own code at the same time as the libraries, not after them
  const pages: Promise<unknown>[] = []
  for (const record of to.matched) {
    const page = record.components?.default
    if (typeof page === 'function') pages.push((page as () => Promise<unknown>)().catch(() => {}))
  }
  // Vuetify and PrimeVue must be installed before a page that uses them is set up
  await Promise.all([
    account ? null : loadVuetify(app),
    READING_PAGES.has(name) ? null : loadPrimeVue(app),
  ])
  // The icon font only styles icons, so it waits until the page's code is in
  // rather than taking bandwidth from it.
  if (!account)
    Promise.all(pages)
      .then(loadIconFont)
      .catch(() => {})
}
