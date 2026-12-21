import { defineConfig } from 'vitest/config'
import vue from '@vitejs/plugin-vue'
import { fileURLToPath, URL } from 'node:url'

// Frontend unit tests (Test Strategy section 4.2). A config of its own: the
// app's vite.config.mts also runs the router, Vuetify, Tailwind and icon
// plugins, which these tests don't need.
export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  test: {
    environment: 'happy-dom',
    include: ['src/**/*.spec.ts'],
    setupFiles: ['src/test/setup.ts'],
    restoreMocks: true,
    coverage: {
      provider: 'v8',
      // Where logic is unit tested; components are tested through Playwright.
      include: ['src/stores/**/*.ts', 'src/utils/**/*.ts', 'src/composables/**/*.ts'],
      // icons.ts imports a module that vite-material-symbols.mts makes at build.
      exclude: ['src/**/*.spec.ts', 'src/utils/icons.ts'],
      reporter: ['text', 'json-summary'],
      // The critical modules of Test Strategy section 5 (TD-2): 90% of
      // branches, per file. Everything else is reported, not enforced.
      thresholds: {
        'src/utils/blockMigrations.ts': { branches: 90 },
        'src/utils/wcagContrast.ts': { branches: 90 },
        'src/composables/useApi.ts': { branches: 90 },
        // Not there yet: the coverage when the gate was added (P1-20). Raise
        // it with the rest of the store's tests (P1-21), never lower it.
        'src/stores/builder.ts': { branches: 40 },
      },
    },
  },
})
