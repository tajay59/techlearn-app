// Code and styles that only some pages need, loaded when one of them opens.
// The list pages (home, Learn, Search, shop) use neither, and on a slow phone
// these downloads would otherwise compete with the page's own pictures.

import { ref, type App } from 'vue'
import type { RouteLocationNormalized } from 'vue-router'

/** Pages that need neither the icon font nor PrimeVue. */
const LIST_PAGES = new Set(['/', '/learn', '/search', '/shop', '/[...path]'])
/** Pages that need the icon font (Vuetify blocks) but not PrimeVue. */
const READING_PAGES = new Set(['/tutorial/[slug]'])

/** True once PrimeVue is installed, so the app shell can show its toasts. */
export const primeVueReady = ref(false)

let icons: Promise<unknown> | null = null
let primeVue: Promise<void> | null = null

function loadIconFont() {
  return (icons ??= import('@mdi/font/css/materialdesignicons.css'))
}

function loadPrimeVue(app: App) {
  return (primeVue ??= (async () => {
    const [{ default: PrimeVue }, { default: Aura }, { default: ToastService }, { default: ConfirmationService }] =
      await Promise.all([
        import('primevue/config'),
        import('@primevue/themes/aura'),
        import('primevue/toastservice'),
        import('primevue/confirmationservice'),
        import('primeicons/primeicons.css'),
      ])
    app.use(PrimeVue, { theme: { preset: Aura, options: { darkModeSelector: '.dark', cssLayer: false } } })
    app.use(ToastService)
    app.use(ConfirmationService)
    primeVueReady.value = true
  })())
}

/** Loads what the page being opened needs, before it is set up. */
export async function loadExtrasFor(app: App, to: RouteLocationNormalized) {
  const name = String(to.name ?? '')
  if (LIST_PAGES.has(name)) return
  // The icon font only styles icons, so the page needn't wait for it. PrimeVue
  // must be installed before a page that uses it is set up.
  loadIconFont()
  if (READING_PAGES.has(name)) return
  // Fetch the page's own code at the same time, not after PrimeVue
  for (const record of to.matched) {
    const page = record.components?.default
    if (typeof page === 'function') (page as () => Promise<unknown>)().catch(() => {})
  }
  await loadPrimeVue(app)
}
