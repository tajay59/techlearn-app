import { createApp } from 'vue'
import { createPinia } from 'pinia'
import * as Sentry from '@sentry/vue'
import PrimeVue from 'primevue/config'
import Aura from '@primevue/themes/aura'
import ToastService from 'primevue/toastservice'
import ConfirmationService from 'primevue/confirmationservice'
import 'primeicons/primeicons.css'
import { config as configureZod } from 'zod/v4/core'
import { createVuetify } from 'vuetify'
import { md3 } from 'vuetify/blueprints'
import '@mdi/font/css/materialdesignicons.css'
import 'katex/dist/katex.min.css'
import './styles/layers.css'
import 'vuetify/styles'
import './styles/tailwind.css'
import './assets/main.css'
import App from './App.vue'
import AppIcon from './components/AppIcon.vue'
import router from './router'
import { useThemeStore } from './stores/theme'
import { useFontPairingStore } from './stores/fontPairing'

// The script policy (nginx.conf) doesn't allow eval, which Zod would otherwise
// try once per page before falling back.
configureZod({ jitless: true })

const vuetify = createVuetify({
  blueprint: md3,
  theme: {
    defaultTheme: 'light',
    utilities: false,
  },
  display: {
    mobileBreakpoint: 'md',
    thresholds: { xs: 0, sm: 600, md: 960, lg: 1280, xl: 1920, xxl: 2560 },
  },
})

const app = createApp(App)

app.use(createPinia())
app.use(router)
app.use(vuetify)
app.use(PrimeVue, {
  theme: {
    preset: Aura,
    options: {
      darkModeSelector: '.dark',
      cssLayer: false,
    },
  },
})
app.use(ToastService)
app.use(ConfirmationService)

const sentryDsn = import.meta.env.VITE_SENTRY_DSN as string | undefined
if (sentryDsn) {
  Sentry.init({
    app,
    dsn: sentryDsn,
    integrations: [Sentry.browserTracingIntegration({ router })],
    tracesSampleRate: 0.1,
  })
}

app.component('AppIcon', AppIcon)
app.mount('#app')

// Load theme from API and inject CSS custom properties
const themeStore = useThemeStore()
themeStore.load()

// Pre-build the font pairing graph so it's ready before any builder opens
const fontPairingStore = useFontPairingStore()
fontPairingStore.fetchPairs()
