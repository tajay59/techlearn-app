import { createApp } from 'vue'
import { createPinia } from 'pinia'
import { config as configureZod } from 'zod/v4/core'
import './styles/layers.css'
import './styles/tailwind.css'
import './assets/main.css'
import App from './App.vue'
import AppIcon from './components/AppIcon.vue'
import router from './router'
import { useThemeStore } from './stores/theme'
import { loadExtrasFor } from './plugins/extras'
import { useLocalIcons } from './utils/icons'

// The script policy (nginx.conf) doesn't allow eval, which Zod would otherwise
// try once per page before falling back.
configureZod({ jitless: true })

const app = createApp(App)

app.use(createPinia())
app.use(router)
// Vuetify, PrimeVue and the icon font load only for the pages that use them
router.beforeEach(to => loadExtrasFor(app, to))
// Start on the first page's now, not after the router's sign-in check
loadExtrasFor(app, router.resolve(location.pathname + location.search + location.hash)).catch(
  () => {},
)

// Error reports (TRD OPS-2), only when the image was built with a DSN. The
// SDK loads in its own file, so pages without it don't download it.
const sentryDsn = import.meta.env.VITE_SENTRY_DSN as string | undefined
if (sentryDsn) {
  import('./utils/errorReporting').then(m => m.startErrorReporting(app, sentryDsn)).catch(() => {})
}

useLocalIcons()
app.component('AppIcon', AppIcon)
app.mount('#app')

// Load theme from API and inject CSS custom properties
const themeStore = useThemeStore()
themeStore.load()
