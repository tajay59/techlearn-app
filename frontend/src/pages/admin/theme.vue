<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["admin"] } }
</route>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useThemeStore } from '@/stores/theme'
import api from '@/composables/useApi'
import { apiErrorMessage } from '@/utils/apiError'
import { loadFonts } from '@/utils/tutorialFonts'
import {
  DEFAULT_BRAND,
  DEFAULT_FONT,
  DEFAULT_RADIUS,
  PRESETS,
  RADII,
  SITE_FONTS,
  deriveDark,
  isHex,
  measureDark,
  measureLight,
  nearestDark,
  nearestLight,
  passesDark,
  passesLight,
  readTheme,
} from '@/utils/brandTheme'
import type { ThemeConfig } from '@/types/theme'
import AdminLayout from '@/components/admin/AdminLayout.vue'
import ColourCheck from '@/components/admin/ColourCheck.vue'
import ThemePreview from '@/components/admin/ThemePreview.vue'

const themeStore = useThemeStore()

// ── What is chosen on the page ─────────────────────────────────────────────

const light = ref(DEFAULT_BRAND)
/** The dark colour the admin set, or null while it is derived. */
const ownDark = ref<string | null>(null)
const radius = ref(DEFAULT_RADIUS)
const family = ref(DEFAULT_FONT.family)

const dark = computed(() => ownDark.value ?? deriveDark(light.value))
const lightOk = computed(() => passesLight(light.value))
const darkOk = computed(() => passesDark(dark.value))

/** As settings-svc stores it. Without brand_primary_dark the server forgets the old one. */
const chosen = computed<ThemeConfig>(() => ({
  brand_primary: light.value,
  ...(ownDark.value && { brand_primary_dark: ownDark.value }),
  border_radius: `${radius.value}px`,
  font_family: family.value,
}))
const saved = ref('')
const dirty = computed(() => saved.value !== '' && JSON.stringify(chosen.value) !== saved.value)

// The whole page shows the choice, for this admin only, until it is saved or left
watch(chosen, theme => themeStore.apply(theme))
onBeforeUnmount(() => {
  if (dirty.value) themeStore.apply(themeStore.theme ?? {})
})

// ── Colours ────────────────────────────────────────────────────────────────

// What is typed is kept apart from the colour, which changes only when it is one
const lightText = ref(light.value)
const darkText = ref('')
watch(light, colour => (lightText.value = colour))
watch(dark, colour => (darkText.value = colour), { immediate: true })

function typed(value: string): string | null {
  const text = value.trim()
  const hex = (text.startsWith('#') ? text : `#${text}`).toLowerCase()
  return isHex(hex) ? hex : null
}
const lightTextBad = computed(() => !typed(lightText.value))
const darkTextBad = computed(() => !typed(darkText.value))
watch(lightText, text => (light.value = typed(text) ?? light.value))
watch(darkText, text => {
  const hex = typed(text)
  if (ownDark.value && hex) ownDark.value = hex
})

function chooseOwnDark() {
  ownDark.value ??= dark.value
}

// ── Load and save ──────────────────────────────────────────────────────────

const loading = ref(true)
const loadFailed = ref(false)
const saving = ref(false)
const message = ref('')
const failed = ref('')

const canSave = computed(
  () =>
    !loading.value &&
    !loadFailed.value &&
    !saving.value &&
    dirty.value &&
    lightOk.value &&
    darkOk.value &&
    !lightTextBad.value &&
    !darkTextBad.value,
)
const state = computed(() => {
  if (loading.value || loadFailed.value) return ''
  if (!lightOk.value || !darkOk.value) return 'Choose a colour that passes to save'
  if (dirty.value) return 'Not saved. Only you see these changes.'
  return message.value
})

async function load() {
  loading.value = true
  loadFailed.value = false
  try {
    const theme = readTheme((await api.get('/settings')).data?.theme ?? {})
    light.value = theme.light.toLowerCase()
    ownDark.value = theme.ownDark?.toLowerCase() ?? null
    radius.value = theme.radius
    family.value = theme.font.family
    saved.value = JSON.stringify(chosen.value)
  } catch {
    loadFailed.value = true
  } finally {
    loading.value = false
  }
}
onMounted(() => {
  loadFonts(SITE_FONTS.map(f => f.name))
  void load()
})

async function save() {
  saving.value = true
  failed.value = ''
  const theme = chosen.value
  try {
    await api.put('/settings', { theme })
    themeStore.inject(theme)
    saved.value = JSON.stringify(theme)
    message.value = 'Saved. Visitors see it when they next load a page.'
  } catch (err) {
    failed.value =
      apiErrorMessage(err) ?? 'The theme wasn’t saved. Check your connection and try again.'
  } finally {
    saving.value = false
  }
}

function useDefaults() {
  light.value = DEFAULT_BRAND
  ownDark.value = null
  radius.value = DEFAULT_RADIUS
  family.value = DEFAULT_FONT.family
}
</script>

<template>
  <AdminLayout>
    <div class="min-h-screen bg-b-surface text-b-ink">
      <header
        class="sticky top-0 z-10 bg-b-card border-b border-b-border px-4 md:px-7 py-2.5 flex flex-wrap items-center gap-x-3 gap-y-2"
      >
        <h1 class="display text-[20px] font-semibold leading-tight mr-auto">Theme</h1>
        <p class="text-[13px] text-b-muted max-md:order-last max-md:w-full" role="status">
          {{ state }}
        </p>
        <VBtn variant="outlined" color="var(--b-ink)" :disabled="loading" @click="useDefaults"
          >Use defaults</VBtn
        >
        <VBtn :disabled="!canSave" :loading="saving" @click="save">Save</VBtn>
      </header>

      <div class="max-w-content px-4 md:px-7 py-7">
        <VAlert v-if="loadFailed" type="error" variant="tonal">
          The theme couldn’t be loaded, so it can’t be changed here now.
          <template #append>
            <VBtn variant="outlined" size="small" @click="load">Try again</VBtn>
          </template>
        </VAlert>

        <div
          v-else-if="loading"
          class="h-[420px] rounded-brand border border-b-border bg-b-card animate-pulse"
          aria-hidden="true"
        />

        <div v-else class="grid gap-7 lg:grid-cols-[minmax(0,1fr)_320px] items-start">
          <div class="bg-b-card border border-b-border rounded-brand divide-y divide-b-border">
            <VAlert v-if="failed" type="error" variant="tonal" class="m-5" role="alert">{{
              failed
            }}</VAlert>

            <!-- Brand colour -->
            <section class="theme-part" aria-labelledby="brand-title">
              <div>
                <h2 id="brand-title" class="theme-title">Brand colour</h2>
                <p class="theme-help">
                  The main buttons, links, the current item, progress bars and the first line of a
                  chart. It has to be dark enough to read as text and to carry white text.
                </p>
              </div>
              <div class="flex flex-col gap-4 min-w-0">
                <div class="flex flex-wrap gap-2" role="radiogroup" aria-label="Preset colours">
                  <label v-for="p in PRESETS" :key="p.light" class="theme-option pl-1.5 pr-3">
                    <input
                      v-model="light"
                      type="radio"
                      name="brand"
                      :value="p.light"
                      class="sr-only"
                    />
                    <span
                      class="w-7 h-7 rounded-chip grid place-items-center text-white"
                      :style="{ background: p.light }"
                    >
                      <AppIcon v-if="light === p.light" icon="check" size="18" />
                    </span>
                    {{ p.name }}
                  </label>
                </div>
                <div class="flex items-start gap-2">
                  <input
                    v-model="light"
                    type="color"
                    class="theme-well"
                    aria-label="Pick a brand colour"
                  />
                  <VTextField
                    v-model="lightText"
                    label="Your own colour"
                    class="theme-hex"
                    maxlength="7"
                    spellcheck="false"
                    density="compact"
                    :error-messages="lightTextBad ? 'Six hex digits, such as #133250' : ''"
                  />
                </div>
                <ColourCheck
                  :colour="light"
                  :checks="measureLight(light)"
                  :nearest="nearestLight(light)"
                  too="light"
                  @use="light = $event"
                />
              </div>
            </section>

            <!-- Dark mode -->
            <section class="theme-part" aria-labelledby="dark-title">
              <div>
                <h2 id="dark-title" class="theme-title">Brand colour in dark mode</h2>
                <p class="theme-help">
                  The site has no dark mode yet. This is the colour it will use, so you can settle
                  it now.
                </p>
              </div>
              <div class="flex flex-col gap-4 min-w-0">
                <div class="flex flex-wrap gap-2" role="radiogroup" aria-label="Dark mode colour">
                  <label class="theme-option px-3">
                    <input
                      type="radio"
                      name="dark"
                      class="sr-only"
                      :checked="!ownDark"
                      @change="ownDark = null"
                    />
                    <AppIcon v-if="!ownDark" icon="check" size="18" />
                    Made from the brand colour
                  </label>
                  <label class="theme-option px-3">
                    <input
                      type="radio"
                      name="dark"
                      class="sr-only"
                      :checked="!!ownDark"
                      @change="chooseOwnDark"
                    />
                    <AppIcon v-if="ownDark" icon="check" size="18" />
                    My own
                  </label>
                </div>
                <div v-if="ownDark" class="flex items-start gap-2">
                  <input
                    v-model="ownDark"
                    type="color"
                    class="theme-well"
                    aria-label="Pick a colour for dark mode"
                  />
                  <VTextField
                    v-model="darkText"
                    label="Your own colour"
                    class="theme-hex"
                    maxlength="7"
                    spellcheck="false"
                    density="compact"
                    :error-messages="darkTextBad ? 'Six hex digits, such as #4e93d5' : ''"
                  />
                </div>
                <ColourCheck
                  data-theme="dark"
                  :colour="dark"
                  :checks="measureDark(dark)"
                  :nearest="nearestDark(dark)"
                  too="dark"
                  @use="ownDark = $event"
                />
              </div>
            </section>

            <!-- Corners -->
            <section class="theme-part" aria-labelledby="radius-title">
              <div>
                <h2 id="radius-title" class="theme-title">Corners</h2>
                <p class="theme-help">
                  Cards, buttons, fields and panels. Chips and tags are never rounder than 4 px.
                </p>
              </div>
              <div class="flex flex-wrap gap-2" role="radiogroup" aria-labelledby="radius-title">
                <label v-for="px in RADII" :key="px" class="theme-option pl-2 pr-3">
                  <input v-model="radius" type="radio" name="radius" :value="px" class="sr-only" />
                  <span
                    class="w-7 h-7 border-t-2 border-l-2 border-b-ink2"
                    :style="{ borderTopLeftRadius: `${px}px` }"
                  />
                  <span class="font-mono text-[12px]">{{ px }} px</span>
                </label>
              </div>
            </section>

            <!-- Font -->
            <section class="theme-part" aria-labelledby="font-title">
              <div>
                <h2 id="font-title" class="theme-title">Site font</h2>
                <p class="theme-help">
                  Text and controls everywhere. Headings stay in Inter Tight and data in JetBrains
                  Mono. Authors choose a tutorial’s own fonts in the builder.
                </p>
              </div>
              <div class="flex flex-col gap-2" role="radiogroup" aria-labelledby="font-title">
                <label
                  v-for="f in SITE_FONTS"
                  :key="f.name"
                  class="theme-option px-3 py-2 w-full justify-between"
                  :style="{ fontFamily: f.family }"
                >
                  <input
                    v-model="family"
                    type="radio"
                    name="font"
                    :value="f.family"
                    class="sr-only"
                  />
                  <span class="flex items-center gap-2 text-[15px] font-medium">
                    {{ f.name }}
                    <AppIcon v-if="family === f.family" icon="check" size="18" />
                  </span>
                  <span class="text-[14px] font-normal text-b-muted truncate max-sm:hidden"
                    >Read the sensor every 250 ms</span
                  >
                </label>
              </div>
            </section>
          </div>

          <aside class="lg:sticky lg:top-20 flex flex-col gap-4" aria-label="Preview">
            <ThemePreview label="Light" />
            <ThemePreview label="Dark, when it comes" data-theme="dark" />
          </aside>
        </div>
      </div>
    </div>
  </AdminLayout>
</template>

<style scoped>
.theme-part {
  display: grid;
  gap: 16px;
  padding: 24px 20px;
}
@media (min-width: 960px) {
  .theme-part {
    grid-template-columns: minmax(0, 5fr) minmax(0, 8fr);
    gap: 32px;
    padding: 28px 24px;
  }
}
.theme-title {
  font-family: var(--font-display);
  font-size: 15px;
  font-weight: 600;
  line-height: 1.35;
}
.theme-help {
  margin-top: 4px;
  max-width: 48ch;
  font-size: 13px;
  line-height: 1.5;
  color: var(--b-muted);
  text-wrap: pretty;
}
.theme-option {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-height: 40px;
  border: 1px solid var(--b-border-2);
  border-radius: var(--brand-radius);
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition:
    border-color 120ms ease-out,
    background-color 120ms ease-out;
}
.theme-option:hover {
  background: var(--b-surface);
}
.theme-option:has(:checked) {
  border-color: var(--brand-primary);
  box-shadow: inset 0 0 0 1px var(--brand-primary);
}
.theme-option:has(:focus-visible),
.theme-well:focus-visible {
  outline: 2px solid var(--focus-ring);
  outline-offset: 2px;
}
.theme-well {
  width: 40px;
  height: 40px;
  flex-shrink: 0;
  padding: 3px;
  border: 1px solid var(--b-border-2);
  border-radius: var(--brand-radius);
  background: var(--b-card);
  cursor: pointer;
}
.theme-well::-webkit-color-swatch-wrapper {
  padding: 0;
}
.theme-well::-webkit-color-swatch {
  border: 0;
  border-radius: var(--chip-radius);
}
.theme-hex {
  max-width: 220px;
}
.theme-hex :deep(input) {
  font-family: var(--font-mono);
}
</style>
