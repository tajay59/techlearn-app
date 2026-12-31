import { defineConfig, devices } from '@playwright/test'
import { BASE_URL, local } from './helpers/env.ts'

// How the browser tests run (Test Strategy section 4.4). README.md says how to
// start the stack they need.
const inCI = !!process.env.CI
const desktop = { viewport: { width: 1280, height: 800 } }

export default defineConfig({
  testDir: './tests',
  outputDir: './test-results',
  globalSetup: './helpers/global-setup.ts',
  // Each test makes the people and tutorials it changes, so they can run side by
  // side. Two at a time is what a CI runner carries beside the whole stack.
  fullyParallel: true,
  workers: process.env.WORKERS ? Number(process.env.WORKERS) : 2,
  forbidOnly: inCI,
  retries: inCI ? 2 : 0,
  timeout: 90_000,
  expect: { timeout: 10_000 },
  reporter: [
    [inCI ? 'github' : 'list'],
    ['html', { open: 'never' }],
    ['./helpers/summary-reporter.ts'],
  ],
  use: {
    baseURL: BASE_URL,
    // The test stack's certificate is its own (docker-compose.test.yml).
    ignoreHTTPSErrors: local,
    locale: 'en-GB',
    timezoneId: 'America/Barbados',
    // A page that isn't moving is what axe and the checks can be sure of. The
    // tests about motion turn it on again.
    contextOptions: { reducedMotion: 'reduce' },
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    // A step that can't be done fails by itself, well inside the test's limit.
    actionTimeout: 15_000,
    navigationTimeout: 30_000,
    video: 'retain-on-failure',
  },
  projects: [
    {
      name: 'chromium',
      grepInvert: /@prod|@faults/,
      use: { ...devices['Desktop Chrome'], ...desktop },
    },
    // The journeys of readers, on a phone's screen with touch.
    { name: 'phone', grep: /@phone/, grepInvert: /@prod|@faults/, use: { ...devices['Pixel 7'] } },
    {
      name: 'firefox',
      grepInvert: /@prod|@faults/,
      use: { ...devices['Desktop Firefox'], ...desktop },
    },
    {
      name: 'webkit',
      grepInvert: /@prod|@faults/,
      // The slowest of the three.
      timeout: 120_000,
      use: {
        ...devices['Desktop Safari'],
        ...desktop,
        // Nobody answers there, so no request to another site leaves (helpers/test.ts).
        proxy: { server: 'http://127.0.0.1:9', bypass: 'localhost,127.0.0.1' },
      },
    },
    // Stops parts of the stack, so nothing else may run on it meanwhile
    // (README.md, "The fault test").
    { name: 'faults', grep: /@faults/, use: { ...devices['Desktop Chrome'], ...desktop } },
    // Read-only, for the live site after a deploy (README.md, "After a deploy").
    { name: 'prod', grep: /@prod/, use: { ...devices['Desktop Chrome'], ...desktop } },
  ],
})
