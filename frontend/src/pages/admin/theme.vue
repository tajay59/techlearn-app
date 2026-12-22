<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["admin"] } }
</route>

<script setup lang="ts">
import { ref, computed, watch, nextTick, onMounted } from 'vue'
import { useThemeStore } from '@/stores/theme'
import api from '@/composables/useApi'
import { loadFonts } from '@/utils/tutorialFonts'
import AdminLayout from '@/components/admin/AdminLayout.vue'

const themeStore = useThemeStore()

const SVG: Record<string, string> = {
  dashboard: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></svg>`,
  bar_chart: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/><line x1="2" y1="20" x2="22" y2="20"/></svg>`,
  article: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>`,
  perm_media: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="2" width="20" height="20" rx="2"/><path d="m2 15 6-6 4 4 4-4 6 6"/><circle cx="8.5" cy="8.5" r="1.5"/></svg>`,
  inventory_2: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 8.35V20a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V8.35A2 2 0 0 1 3.26 6.5l8-3.2a2 2 0 0 1 1.48 0l8 3.2A2 2 0 0 1 22 8.35z"/><path d="M6 18h12"/><path d="M6 14h12"/><rect x="8" y="10" width="8" height="4"/></svg>`,
  group: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>`,
  manage_history: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l4 2"/></svg>`,
  sensors: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5.636 5.636a9 9 0 1 0 12.728 0"/><path d="M8.464 8.464a5 5 0 1 0 7.072 0"/><circle cx="12" cy="12" r="1"/></svg>`,
  palette: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="13.5" cy="6.5" r=".5"/><circle cx="17.5" cy="10.5" r=".5"/><circle cx="8.5" cy="7.5" r=".5"/><circle cx="6.5" cy="12.5" r=".5"/><path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10c.926 0 1.648-.746 1.648-1.688 0-.437-.18-.835-.437-1.125-.29-.289-.438-.652-.438-1.125a1.64 1.64 0 0 1 1.668-1.668h1.996c3.051 0 5.555-2.503 5.555-5.554C21.965 6.012 17.461 2 12 2z"/></svg>`,
  settings: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>`,
  check: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>`,
  add: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>`,
  check_circle: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>`,
  error: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>`,
  progress_activity: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-6.219-8.56"/></svg>`,
}

// ── State ──────────────────────────────────────────────────────────────────

const loading = ref(true)
const saving = ref(false)
const dirty = ref(false)
const toast = ref<{ msg: string; type: 'ok' | 'err' } | null>(null)

// Primary colour
const brandPrimary = ref('#133250')
const presetSwatches = [
  '#133250', // navy (default)
  '#1F8A5B', // green
  '#3B82F6', // blue
  '#C2622A', // terracotta
  '#8B5CF6', // purple
  '#111111', // near-black
]

// Border radius
const borderRadiusPx = ref(6)
const RADIUS_PRESETS = [0, 3, 6, 10, 16, 24]

// Font
const fontKey = ref('geist')
const FONTS = [
  {
    key: 'geist',
    name: 'Geist',
    meta: 'sans-serif · variable',
    family: 'Geist, system-ui, sans-serif',
  },
  {
    key: 'inter-tight',
    name: 'Inter Tight',
    meta: 'sans-serif · display',
    family: '"Inter Tight", system-ui, sans-serif',
  },
  {
    key: 'source-serif',
    name: 'Source Serif 4',
    meta: 'serif · editorial',
    family: '"Source Serif 4", Georgia, serif',
  },
  {
    key: 'jetbrains-mono',
    name: 'JetBrains Mono',
    meta: 'monospace · for code only',
    family: '"JetBrains Mono", monospace',
  },
]

const selectedFont = computed(() => FONTS.find(f => f.key === fontKey.value) ?? FONTS[0])

// ── Preview on this page ──────────────────────────────────────────────────

watch([brandPrimary, borderRadiusPx, fontKey], () => {
  dirty.value = true
  previewCss()
})

function previewCss() {
  const root = document.documentElement
  root.style.setProperty('--brand-primary', brandPrimary.value)
  root.style.setProperty('--border-radius', `${borderRadiusPx.value}px`)
  root.style.setProperty('--font-family', selectedFont.value.family)
}

// ── Hex → OKLCH (Björn Ottosson's OKLab) ───────────────────────────────────

function oklchToDisplay(hex: string): string {
  const [r, g, b] = [1, 3, 5].map(i => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4
  })
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
  const L = 0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s
  const A = 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s
  const B = 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s
  const C = Math.hypot(A, B)
  const H = C < 0.0005 ? 0 : ((Math.atan2(B, A) * 180) / Math.PI + 360) % 360
  return `oklch(${(L * 100).toFixed(1)}% ${C.toFixed(3)} ${H.toFixed(1)})`
}

// ── Load / Save ────────────────────────────────────────────────────────────

onMounted(async () => {
  loadFonts(['Source Serif 4'])
  try {
    const res = await api.get('/settings')
    const t = res.data?.theme ?? {}
    if (t.brand_primary) brandPrimary.value = t.brand_primary
    if (t.border_radius_px !== undefined) borderRadiusPx.value = t.border_radius_px
    else if (t.border_radius) {
      const n = parseInt(t.border_radius)
      if (!isNaN(n)) borderRadiusPx.value = n
    }
    if (t.font_key) fontKey.value = t.font_key
  } catch {
    /* use defaults */
  } finally {
    loading.value = false
    await nextTick() // the watcher above marks the loaded values as a change
    dirty.value = false
  }
})

function showToast(msg: string, type: 'ok' | 'err') {
  toast.value = { msg, type }
  setTimeout(() => {
    toast.value = null
  }, 3000)
}

async function save() {
  saving.value = true
  try {
    const themePayload = {
      brand_primary: brandPrimary.value,
      border_radius: `${borderRadiusPx.value}px`,
      border_radius_px: borderRadiusPx.value,
      font_key: fontKey.value,
      font_family: selectedFont.value.family,
    }
    await api.put('/settings', { theme: themePayload })
    themeStore.inject({ ...themeStore.theme, ...themePayload } as any)
    dirty.value = false
    showToast('Theme saved. Visitors see it when they next load a page.', 'ok')
  } catch {
    showToast('Failed to save', 'err')
  } finally {
    saving.value = false
  }
}

async function reset() {
  brandPrimary.value = '#133250'
  borderRadiusPx.value = 6
  fontKey.value = 'geist'
  previewCss()
  dirty.value = false
}

// ── Hex input handling ─────────────────────────────────────────────────────

function onHexInput(val: string) {
  const clean = val.startsWith('#') ? val : `#${val}`
  if (/^#[0-9a-fA-F]{6}$/.test(clean)) {
    brandPrimary.value = clean.toUpperCase()
  }
}

// ── Preview progress ───────────────────────────────────────────────────────

const previewProgress = ref(32)
</script>

<template>
  <AdminLayout>
    <!-- ── Main ─────────────────────────────────────────────────────────────── -->
    <div class="flex-1 flex flex-col min-w-0">
      <!-- Header -->
      <header class="h-14 bg-white border-b border-gray-200 flex items-center px-8 gap-3">
        <div class="flex-1">
          <p
            class="text-[10px] text-gray-400 uppercase tracking-widest font-medium leading-none mb-1"
          >
            Platform / Theme
          </p>
          <h1 class="text-base font-semibold text-gray-900 leading-none">Brand &amp; typography</h1>
        </div>
        <span class="text-xs text-gray-400 font-mono hidden lg:block">{{
          dirty ? 'unsaved · only you see these changes' : 'saved'
        }}</span>
        <button
          class="px-3 py-1.5 rounded-lg text-sm border border-gray-200 text-gray-600 hover:bg-gray-50 transition-colors"
          @click="reset"
        >
          Reset
        </button>
        <button
          :disabled="saving || loading"
          class="flex items-center gap-1.5 px-4 py-1.5 rounded-lg text-sm font-medium transition-colors"
          :class="
            saving
              ? 'bg-blue-400 cursor-not-allowed text-white'
              : 'bg-blue-600 hover:bg-blue-700 text-white'
          "
          @click="save"
        >
          <span
            v-if="saving"
            class="w-4 h-4 flex items-center animate-spin"
            v-html="SVG.progress_activity"
          ></span>
          {{ saving ? 'Saving…' : 'Save' }}
        </button>
      </header>

      <!-- Toast -->
      <Transition name="fade">
        <div
          v-if="toast"
          class="fixed top-5 right-5 z-50 flex items-center gap-2 px-4 py-3 rounded-xl shadow-lg text-sm font-medium"
          :class="toast.type === 'ok' ? 'bg-green-500 text-white' : 'bg-red-500 text-white'"
        >
          <span
            class="w-4 h-4 flex items-center"
            v-html="toast.type === 'ok' ? SVG.check_circle : SVG.error"
          ></span>
          {{ toast.msg }}
        </div>
      </Transition>

      <!-- Content: left cards + right preview -->
      <div class="flex-1 flex min-h-0 overflow-hidden">
        <!-- Left: editor cards -->
        <div class="flex-1 overflow-y-auto p-8 space-y-5 min-w-0">
          <!-- Loading skeleton -->
          <template v-if="loading">
            <div
              v-for="n in 3"
              :key="n"
              class="h-48 bg-white rounded-2xl border border-gray-200 animate-pulse"
            />
          </template>

          <template v-else>
            <!-- ── Primary colour ──────────────────────────────────────── -->
            <section class="bg-white rounded-2xl border border-gray-200 p-6">
              <p class="text-[10px] font-semibold text-gray-400 tracking-widest mb-2">
                --BRAND-PRIMARY
              </p>
              <h2 class="text-lg font-semibold text-gray-900 mb-1">Primary colour</h2>
              <p class="text-sm text-gray-500 mb-5">
                Applied to buttons, links, focus rings, progress bars and brand accents. Use a
                single colour with strong contrast against both surfaces.
              </p>

              <!-- Swatches -->
              <div class="flex items-center gap-2 mb-5">
                <button
                  v-for="swatch in presetSwatches"
                  :key="swatch"
                  class="w-11 h-11 rounded-xl border-2 transition-all flex items-center justify-center shrink-0"
                  :style="{ backgroundColor: swatch }"
                  :class="
                    brandPrimary === swatch
                      ? 'border-gray-900 scale-105'
                      : 'border-transparent hover:scale-105'
                  "
                  @click="brandPrimary = swatch"
                >
                  <span
                    v-if="brandPrimary === swatch"
                    class="w-[18px] h-[18px] flex items-center text-white"
                    style="text-shadow: 0 1px 2px rgba(0, 0, 0, 0.4)"
                    v-html="SVG.check"
                  ></span>
                </button>

                <!-- Custom colour picker -->
                <label
                  class="w-11 h-11 rounded-xl border-2 border-dashed border-gray-200 flex items-center justify-center cursor-pointer hover:border-gray-400 transition-colors shrink-0"
                >
                  <span
                    class="w-[18px] h-[18px] flex items-center text-gray-400"
                    v-html="SVG.add"
                  ></span>
                  <input
                    type="color"
                    :value="brandPrimary"
                    class="sr-only"
                    @input="brandPrimary = ($event.target as HTMLInputElement).value"
                  />
                </label>
              </div>

              <!-- HEX + OKLCH inputs -->
              <div class="flex items-center gap-4">
                <div class="flex items-center gap-3">
                  <span class="text-xs font-semibold text-gray-400 tracking-widest w-8">HEX</span>
                  <input
                    :value="brandPrimary"
                    type="text"
                    class="px-3 py-2 rounded-lg border border-gray-200 text-sm font-mono w-32 focus:outline-none focus:border-blue-400"
                    @change="onHexInput(($event.target as HTMLInputElement).value)"
                  />
                </div>
                <div class="flex items-center gap-3">
                  <span class="text-xs font-semibold text-gray-400 tracking-widest">OKLCH</span>
                  <input
                    :value="oklchToDisplay(brandPrimary)"
                    type="text"
                    readonly
                    class="px-3 py-2 rounded-lg border border-gray-100 text-sm font-mono w-64 bg-gray-50 text-gray-500 focus:outline-none cursor-default"
                  />
                </div>
              </div>
            </section>

            <!-- ── Border radius ───────────────────────────────────────── -->
            <section class="bg-white rounded-2xl border border-gray-200 p-6">
              <p class="text-[10px] font-semibold text-gray-400 tracking-widest mb-2">
                --BRAND-RADIUS
              </p>
              <h2 class="text-lg font-semibold text-gray-900 mb-1">Border radius</h2>
              <p class="text-sm text-gray-500 mb-5">
                Shared across buttons, cards, inputs, and image frames.
              </p>

              <!-- Slider -->
              <div class="flex items-center gap-4 mb-5">
                <input
                  v-model.number="borderRadiusPx"
                  type="range"
                  min="0"
                  max="24"
                  step="1"
                  class="flex-1 accent-blue-600 h-1.5 rounded-full cursor-pointer"
                />
                <span class="text-sm text-gray-600 tabular-nums w-12 text-right"
                  >{{ borderRadiusPx }} px</span
                >
              </div>

              <!-- Quick-pick buttons -->
              <div class="flex items-center gap-2">
                <button
                  v-for="px in RADIUS_PRESETS"
                  :key="px"
                  class="w-11 h-9 flex items-center justify-center text-sm border transition-colors"
                  :style="{ borderRadius: `${Math.min(px, 6)}px` }"
                  :class="
                    borderRadiusPx === px
                      ? 'bg-blue-50 border-blue-400 text-blue-700 font-medium'
                      : 'border-gray-200 text-gray-600 hover:border-gray-400'
                  "
                  @click="borderRadiusPx = px"
                >
                  {{ px }}
                </button>
              </div>
            </section>

            <!-- ── Typography ──────────────────────────────────────────── -->
            <section class="bg-white rounded-2xl border border-gray-200 p-6">
              <p class="text-[10px] font-semibold text-gray-400 tracking-widest mb-2">
                --BRAND-FONT
              </p>
              <h2 class="text-lg font-semibold text-gray-900 mb-1">Typography</h2>
              <p class="text-sm text-gray-500 mb-5">
                Body font for the public site, builder UI, and admin.
              </p>

              <div class="space-y-2">
                <label
                  v-for="font in FONTS"
                  :key="font.key"
                  class="flex items-center gap-4 p-4 rounded-xl border cursor-pointer transition-all"
                  :class="
                    fontKey === font.key
                      ? 'border-blue-400 bg-blue-50/50 ring-1 ring-blue-400'
                      : 'border-gray-200 hover:border-gray-300'
                  "
                >
                  <!-- Radio -->
                  <div
                    class="w-4 h-4 rounded-full border-2 flex items-center justify-center shrink-0"
                    :class="fontKey === font.key ? 'border-blue-600' : 'border-gray-300'"
                  >
                    <div v-if="fontKey === font.key" class="w-2 h-2 rounded-full bg-blue-600"></div>
                  </div>

                  <!-- Name + meta -->
                  <div class="flex-1 min-w-0">
                    <p
                      class="text-sm font-semibold text-gray-900"
                      :style="{ fontFamily: font.family }"
                    >
                      {{ font.name }}
                    </p>
                    <p class="text-xs text-gray-400">{{ font.meta }}</p>
                  </div>

                  <!-- Preview -->
                  <span
                    class="text-sm text-gray-400 shrink-0 tracking-wide"
                    :style="{ fontFamily: font.family }"
                    >Aa Bb 0123 → ←</span
                  >

                  <input type="radio" :value="font.key" v-model="fontKey" class="sr-only" />
                </label>
              </div>
            </section>
          </template>
        </div>

        <!-- Right: live preview panel -->
        <div class="w-72 shrink-0 border-l border-gray-200 bg-white flex flex-col">
          <div class="px-5 py-4 border-b border-gray-100">
            <p class="text-[10px] font-semibold text-gray-400 tracking-widest">
              PREVIEW · SAMPLE TUTORIAL
            </p>
          </div>

          <div class="flex-1 p-5 overflow-y-auto space-y-4">
            <!-- Tutorial card preview -->
            <div class="rounded-xl border border-gray-200 overflow-hidden">
              <!-- Card header -->
              <div class="px-4 pt-4 pb-3 border-b border-gray-100">
                <div class="flex items-center gap-2 mb-2">
                  <span
                    class="text-[9px] font-bold text-gray-400 tracking-widest"
                    :style="{ fontFamily: selectedFont.family }"
                    >VUE · IOT</span
                  >
                </div>
                <h3
                  class="text-base font-bold text-gray-900 leading-tight"
                  :style="{ fontFamily: selectedFont.family }"
                >
                  Realtime MQTT
                </h3>
                <p class="text-xs text-gray-400 mt-1" :style="{ fontFamily: selectedFont.family }">
                  22 min
                </p>
              </div>

              <!-- Buttons -->
              <div class="p-4 space-y-2">
                <button
                  class="w-full py-2.5 text-sm font-semibold text-white transition-colors"
                  :style="{
                    backgroundColor: brandPrimary,
                    borderRadius: `${borderRadiusPx}px`,
                    fontFamily: selectedFont.family,
                  }"
                >
                  Continue →
                </button>
                <button
                  class="w-full py-2.5 text-sm font-medium text-gray-700 border border-gray-200 transition-colors"
                  :style="{
                    borderRadius: `${borderRadiusPx}px`,
                    fontFamily: selectedFont.family,
                  }"
                >
                  Take quiz
                </button>
              </div>

              <!-- Progress -->
              <div class="px-4 pb-4">
                <p
                  class="text-xs text-gray-500 mb-1.5"
                  :style="{ fontFamily: selectedFont.family }"
                >
                  progress {{ previewProgress }}%
                </p>
                <div class="h-1.5 bg-gray-100 rounded-full overflow-hidden">
                  <div
                    class="h-full rounded-full transition-all duration-500"
                    :style="{ width: `${previewProgress}%`, backgroundColor: brandPrimary }"
                  />
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </AdminLayout>
</template>

<style scoped>
@keyframes spin {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}
@keyframes pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
}
.animate-spin {
  animation: spin 0.8s linear infinite;
}
.animate-pulse {
  animation: pulse 1.5s ease-in-out infinite;
}
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.25s;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
