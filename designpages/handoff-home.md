# Home page · TechLearn — Claude Code handoff

Build the public **home / landing** page for TechLearn (internal engineering learning platform) in **Vue 3 + Vuetify 3 + Tailwind CSS**, matching the approved design **Direction B · Mainline** (technical editorial). The page must look pixel-equivalent to the prototype.

> Reference prototype: `index.html` in the design project. The home page lives in `b-home.jsx`. The advertisement banner with image/video drop-zones lives in `home-banner.jsx` (look at `BHomeBanner`). The reusable footer lives at the bottom of `direction-b.jsx` (`BFooter`).

---

## 0 · Stack & assumptions

- **Vue 3.4+** with `<script setup>` and the Composition API.
- **Vuetify 3.5+** for component primitives (carousel, chips, buttons, progress, dividers). Configure with a **custom theme** so brand colour, radius and font live in CSS custom properties — not Vuetify defaults — because the admin's Theme page changes them at runtime.
- **Tailwind CSS 3.4+** for layout, spacing, type, flex/grid utility classes. Do **not** use Vuetify's spacing/grid utilities — use Tailwind for those so the design stays portable.
- **No Vuetify icon font.** Use inline SVG (the prototype uses a small icon system in `shared.jsx` — port the relevant glyphs).
- **No emoji**. No filler content. No placeholder text beyond what the prototype already shows.
- Page is **fully responsive** but the primary breakpoint to nail is desktop (≥ 1200 px content width). Mobile follows once the desktop is right.
- **Voice:** Mainline is the *technical editorial* direction — mono everywhere there's metadata, lowercase for system-y labels (slugs, SKUs, statuses), sans-display headings using Inter Tight. Save sentence case for body copy. **No serif anywhere.**

---

## 1 · Setup commands

```bash
npm create vite@latest techlearn-web -- --template vue
cd techlearn-web
npm install vuetify@^3.5
npm install -D tailwindcss postcss autoprefixer
npx tailwindcss init -p
```

`src/main.ts`:
```ts
import { createApp } from 'vue'
import { createVuetify } from 'vuetify'
import 'vuetify/styles'
import './assets/main.css'             // Tailwind + font imports + CSS-var theme
import App from './App.vue'

const vuetify = createVuetify({
  theme: {
    defaultTheme: 'mainline',
    themes: {
      mainline: {
        dark: false,
        colors: {
          background: '#f8f9fb',
          surface:    '#ffffff',
          primary:    '#1f8a5b',
          'on-surface': '#0e1116',
          'surface-variant': '#eef0f4',
          outline:    '#e4e7ed',
        },
      },
    },
  },
  defaults: {
    VBtn:  { variant: 'flat', rounded: 'md' },        // 6 px ≈ 'md'
    VCard: { rounded: 'md', elevation: 0 },
    VChip: { variant: 'tonal', size: 'small' },
  },
})

createApp(App).use(vuetify).mount('#app')
```

---

## 2 · Design tokens

Put these in `src/assets/main.css` **above** the Tailwind directives so they're available everywhere:

```css
@import url('https://fonts.googleapis.com/css2?family=Geist:wght@300;400;500;600;700&family=Inter+Tight:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

:root {
  --brand-primary: #1f8a5b;       /* emerald — overrideable by admin */
  --brand-radius:  6px;
  --brand-font:    'Geist';

  /* Mainline palette — DO NOT change without redoing the design */
  --b-surface:   #f8f9fb;
  --b-surface-2: #eef0f4;
  --b-card:      #ffffff;
  --b-ink:       #0e1116;
  --b-ink-2:     #2b323d;
  --b-muted:     #5b6573;
  --b-faint:     #9aa1ac;
  --b-border:    #e4e7ed;
  --b-border-2:  #d3d7df;

  --font-display: 'Inter Tight', var(--brand-font), system-ui, sans-serif;
  --font-sans:    var(--brand-font), 'Geist', system-ui, sans-serif;
  --font-mono:    'JetBrains Mono', ui-monospace, monospace;
}

@tailwind base;
@tailwind components;
@tailwind utilities;

/* Component-class helpers used in many files */
.kicker {
  font-family: var(--font-mono);
  font-size: 11px;
  letter-spacing: .06em;
  text-transform: uppercase;
  color: var(--b-muted);
  display: inline-flex;
  align-items: center;
  gap: .5rem;
}
.display {
  font-family: var(--font-display);
  letter-spacing: -0.02em;
  font-feature-settings: "ss01", "cv11";
}
```

`tailwind.config.js`:
```js
export default {
  content: ['./index.html', './src/**/*.{vue,ts,js}'],
  theme: {
    extend: {
      colors: {
        b: {
          surface:  'var(--b-surface)',
          surface2: 'var(--b-surface-2)',
          card:     'var(--b-card)',
          ink:      'var(--b-ink)',
          ink2:     'var(--b-ink-2)',
          muted:    'var(--b-muted)',
          faint:    'var(--b-faint)',
          border:   'var(--b-border)',
          border2:  'var(--b-border-2)',
        },
        brand: 'var(--brand-primary)',
      },
      borderRadius: { brand: 'var(--brand-radius)' },
      fontFamily: {
        display: ['var(--font-display)'],
        sans:    ['var(--font-sans)'],
        mono:    ['var(--font-mono)'],
      },
      maxWidth: { content: '1200px' },
    },
  },
}
```

---

## 3 · File structure

```
src/
  pages/
    HomeView.vue
  components/
    home/
      HomeBanner.vue          ← large ad slideshow (image OR video per slide)
      MediaSlot.vue           ← drag-drop image-or-video target, persists per slot
      HomeHero.vue            ← text left, live instrument cluster right
      StatsBar.vue            ← 5-column mono stats with deltas
      FreshFromTheTeam.vue    ← 4-up tutorial cards with TUT-IDs
      TracksGrid.vue
      HardwareStrip.vue       ← 4-up product cards
      ContributeBlock.vue
    layout/
      TheTopNav.vue
      TheFooter.vue
    ui/
      MonoKicker.vue          ← mono uppercase label
      IconArrow.vue           ← →
      IconSearch.vue
      IconPen.vue
      IconPlus.vue
  composables/
    useTutorials.ts
    useShop.ts
    useCarousel.ts
  assets/main.css
```

---

## 4 · Page composition — `HomeView.vue`

```vue
<script setup lang="ts">
import TheTopNav from '@/components/layout/TheTopNav.vue'
import HomeBanner from '@/components/home/HomeBanner.vue'
import HomeHero from '@/components/home/HomeHero.vue'
import StatsBar from '@/components/home/StatsBar.vue'
import FreshFromTheTeam from '@/components/home/FreshFromTheTeam.vue'
import TracksGrid from '@/components/home/TracksGrid.vue'
import HardwareStrip from '@/components/home/HardwareStrip.vue'
import ContributeBlock from '@/components/home/ContributeBlock.vue'
import TheFooter from '@/components/layout/TheFooter.vue'
</script>

<template>
  <main class="bg-b-surface text-b-ink min-h-screen font-sans">
    <TheTopNav active="home" />
    <HomeBanner />            <!-- large advert slideshow with media drop slots -->
    <HomeHero />              <!-- text left, instrument cluster right -->
    <StatsBar />              <!-- 5 mono stat columns -->
    <FreshFromTheTeam />      <!-- 4-up tutorial cards -->
    <TracksGrid />            <!-- 6 track cards in 3 cols -->
    <HardwareStrip />         <!-- 4 featured products -->
    <ContributeBlock />
    <TheFooter />
  </main>
</template>
```

Every section uses `max-w-content mx-auto px-7` (1200 px rails, 28 px padding) **except** the stats bar, which is a full-width single-row band.

---

## 5 · Top nav — `TheTopNav.vue`

Square logo + lowercase wordmark + version chip.

```vue
<script setup lang="ts">
defineProps<{ active?: 'home' | 'learn' | 'shop' | 'reference' | 'change' }>()
const items = [
  { id: 'home',      label: 'Home' },
  { id: 'learn',     label: 'Learn' },
  { id: 'shop',      label: 'Shop' },
  { id: 'reference', label: 'Reference' },
  { id: 'change',    label: 'Changelog' },
]
</script>

<template>
  <header class="bg-b-card border-b border-b-border">
    <div class="max-w-content mx-auto px-7 py-3 flex items-center gap-7">
      <RouterLink to="/" class="flex items-center gap-2.5">
        <svg width="22" height="22" viewBox="0 0 22 22">
          <rect x="1" y="1" width="20" height="20" rx="4" :style="{ fill: 'var(--brand-primary)' }" />
          <path d="M6 11 L10 15 L16 7" fill="none" stroke="white" stroke-width="2"
                stroke-linecap="round" stroke-linejoin="round" />
        </svg>
        <span class="display font-semibold text-[16px] tracking-tight">techlearn</span>
        <span class="ml-1 px-1.5 py-px rounded-sm bg-b-surface2 font-mono text-[10px]
                     text-b-muted tracking-wider">v3.2.0</span>
      </RouterLink>

      <nav class="flex gap-[22px] text-[13px] font-medium text-b-ink2">
        <RouterLink v-for="n in items" :key="n.id"
                    :to="`/${n.id === 'home' ? '' : n.id}`"
                    class="relative"
                    :class="active === n.id ? 'text-b-ink font-semibold' : 'text-b-muted'">
          {{ n.label }}
          <span v-if="active === n.id"
                class="absolute left-0 right-0 -bottom-3.5 h-0.5"
                :style="{ background: 'var(--brand-primary)' }" />
        </RouterLink>
      </nav>

      <div class="flex-1" />

      <v-text-field
        density="compact" hide-details variant="outlined"
        placeholder="search the platform…"
        prepend-inner-icon="$search"
        class="w-[240px] font-mono !text-[11.5px]"
        rounded="brand"
      />
      <v-btn class="!rounded-brand !border !border-b-border !bg-b-card !text-b-ink !font-medium" variant="outlined">
        Sign in
      </v-btn>
    </div>
  </header>
</template>
```

> The search placeholder is set in mono (11.5 px) — important to the Mainline voice. Override Vuetify's input typography in `src/assets/vuetify-overrides.css` if you can't get it through props.

---

## 6 · Banner slideshow — `HomeBanner.vue`

Large advertisement carousel with **5 slides** mixing featured tutorials and products. **Each slide has a media slot that accepts EITHER an image OR a video** (drag-drop with localStorage persistence per slide).

Mainline layout puts **media on the LEFT** and text on the **right** (opposite of Direction A). Bottom controls use small square prev/next + a row of clickable mono-labelled slide chips with the brand-primary progress underline.

```vue
<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch } from 'vue'
import MediaSlot from './MediaSlot.vue'
import MonoKicker from '@/components/ui/MonoKicker.vue'
import IconArrow from '@/components/ui/IconArrow.vue'

interface BannerSlide {
  id: string                            // stable id → media slot key
  kind: 'tutorial' | 'product'
  eyebrow: string
  tag: string                           // slug or SKU
  title: string
  desc: string
  cta: string
  href: string
  meta: string
  mediaLabel: string                    // empty-state hint inside the slot
  accentDot: string                     // CSS colour for the eyebrow dot
}

const slides: BannerSlide[] = [
  { id: 'banner-1', kind: 'tutorial', eyebrow: 'Featured tutorial',
    tag: 'realtime-mqtt-vue3',
    title: 'Build a real-time MQTT dashboard with Vue 3 — start to finish.',
    desc: 'Stream live broker data into reactive gauges and time-series charts using a single composable. 22 min, intermediate.',
    cta: 'Start tutorial', href: '/learn/realtime-mqtt-vue3',
    meta: 'Priya Anand · Vue · IoT',
    mediaLabel: 'Drop hero image or video',
    accentDot: 'var(--brand-primary)' },
  { id: 'banner-2', kind: 'product', eyebrow: 'New in shop · save $9',
    tag: 'TL-PCB-202',
    title: 'Vue 3 IoT Starter Kit — everything for the MQTT tutorial in one box.',
    desc: 'ESP32-S3, BME280, INA219, the carrier PCB, a USB-C cable, and a jumper kit. Bundle saves $9 vs buying separately.',
    cta: 'Add to cart · $64', href: '/shop/TL-PCB-202',
    meta: 'In stock · ships same-day',
    mediaLabel: 'Drop product photo or unboxing clip',
    accentDot: '#1f8a5b' },
  { id: 'banner-3', kind: 'tutorial', eyebrow: 'Just published',
    tag: 'progress-not-completion',
    title: 'Progress, not completion — why partial-read metrics matter.',
    desc: 'How we redesigned the reader-progress UI to reward partial completion and stop punishing skimmers.',
    cta: 'Read article', href: '/learn/progress-not-completion',
    meta: 'Sara Ekberg · Pedagogy · 8 min',
    mediaLabel: 'Drop article cover image or video',
    accentDot: 'var(--brand-primary)' },
  { id: 'banner-4', kind: 'product', eyebrow: 'Staff pick · best for IoT',
    tag: 'TL-MCU-001',
    title: 'ESP32-S3 DevKit — the board we reach for first.',
    desc: 'Dual-core Xtensa, Wi-Fi, BLE 5. The microcontroller behind every MQTT-over-Wi-Fi tutorial in our IoT track.',
    cta: 'View product · $18.50', href: '/shop/TL-MCU-001',
    meta: '124 in stock · used in 2 tutorials',
    mediaLabel: 'Drop board photo or demo video',
    accentDot: '#1f8a5b' },
  { id: 'banner-5', kind: 'tutorial', eyebrow: 'Track spotlight · Platform',
    tag: 'collab-locks',
    title: 'Collaborative locks without a backend queue.',
    desc: 'A small lease + heartbeat protocol that keeps one editor in a tutorial at a time. Advanced platform tutorial.',
    cta: 'Open tutorial', href: '/learn/collab-locks',
    meta: 'Marcus Tan · Platform · 9 min',
    mediaLabel: 'Drop cover image or animated demo',
    accentDot: 'var(--brand-primary)' },
]

const index = ref(0)
const paused = ref(false)
let timer: number | undefined
const INTERVAL = 6500
function start () { stop(); if (!paused.value) timer = window.setInterval(next, INTERVAL) }
function stop  () { if (timer) clearInterval(timer) }
function next  () { index.value = (index.value + 1) % slides.length; start() }
function prev  () { index.value = (index.value - 1 + slides.length) % slides.length; start() }
function go    (n: number) { index.value = n; start() }
onMounted(start); onUnmounted(stop)
watch(paused, (p) => (p ? stop() : start()))
</script>

<template>
  <section class="border-b border-b-border bg-b-card"
            @mouseenter="paused = true" @mouseleave="paused = false">
    <div class="max-w-content mx-auto px-7 pt-5 pb-5.5">
      <!-- Top bar -->
      <div class="flex items-center gap-3 mb-3.5">
        <MonoKicker>
          <span class="inline-block w-[5px] h-[5px] rounded-full"
                :style="{ background: 'var(--brand-primary)' }" />
          FEATURED · advertisements
        </MonoKicker>
        <span class="flex-1 h-px bg-b-border" />
        <span class="font-mono text-[10.5px] text-b-muted tracking-wider">
          {{ String(index + 1).padStart(2, '0') }} / {{ String(slides.length).padStart(2, '0') }}
          · auto 6.5s
        </span>
      </div>

      <!-- SLIDE -->
      <article :key="index"
                class="relative rounded-brand overflow-hidden bg-b-surface border border-b-border
                       grid grid-cols-[1fr_minmax(0,460px)] min-h-[440px] banner-fade">
        <!-- MEDIA (LEFT) -->
        <div class="border-r border-b-border">
          <MediaSlot :id="'b-' + slides[index].id" :placeholder="slides[index].mediaLabel" tone="cool" />
        </div>

        <!-- TEXT (RIGHT) -->
        <div class="px-8 py-8 flex flex-col">
          <MonoKicker>
            <span class="inline-block w-[5px] h-[5px] rounded-full"
                  :style="{ background: slides[index].accentDot }" />
            {{ slides[index].eyebrow }}
          </MonoKicker>

          <h2 class="display text-[30px] leading-[1.1] font-semibold mt-3">
            {{ slides[index].title }}
          </h2>
          <p class="text-[14px] leading-[1.55] text-b-muted mt-3">
            {{ slides[index].desc }}
          </p>

          <!-- Tag pill row -->
          <div class="mt-4 flex items-center gap-2.5 flex-wrap">
            <span class="font-mono text-[11px] text-b-muted px-2 py-1 rounded
                         bg-b-card border border-b-border">
              {{ slides[index].kind === 'tutorial'
                  ? '/learn/' + slides[index].tag
                  : 'SKU · ' + slides[index].tag }}
            </span>
            <span class="font-mono text-[11px] text-b-muted">{{ slides[index].meta }}</span>
          </div>

          <div class="mt-auto pt-5.5">
            <RouterLink :to="slides[index].href"
                        class="px-4 py-2.5 rounded-brand text-white text-[13px] font-semibold
                               no-underline inline-flex items-center gap-2"
                        :style="{ background: 'var(--brand-primary)' }">
              {{ slides[index].cta }} <IconArrow />
            </RouterLink>
          </div>
        </div>
      </article>

      <!-- CONTROLS — square arrows + clickable slide chips + kind label -->
      <div class="mt-3.5 grid grid-cols-[auto_1fr_auto] gap-3 items-center">
        <div class="flex gap-1">
          <button class="w-7 h-7 rounded border border-b-border bg-b-card text-b-ink2
                         inline-flex items-center justify-center"
                  @click="prev" aria-label="Previous slide">
            <span class="rotate-180 inline-flex"><IconArrow /></span>
          </button>
          <button class="w-7 h-7 rounded border border-b-border bg-b-card text-b-ink2
                         inline-flex items-center justify-center"
                  @click="next" aria-label="Next slide">
            <IconArrow />
          </button>
        </div>

        <div class="flex gap-1.5 overflow-hidden">
          <button v-for="(s, i) in slides" :key="s.id"
                  class="flex-1 px-2.5 py-1.5 text-left flex flex-col gap-0.5 min-w-0 relative
                         border-l-2"
                  :class="i === index ? 'bg-b-surface2 border-brand'
                                       : 'bg-transparent border-b-border'"
                  @click="go(i)" :aria-label="`Go to slide ${i + 1}`">
            <span class="font-mono text-[9px] tracking-wider font-semibold"
                  :class="i === index ? '' : 'text-b-faint'"
                  :style="i === index ? { color: 'var(--brand-primary)' } : null">
              {{ String(i + 1).padStart(2, '0') }} · {{ s.kind.toUpperCase() }}
            </span>
            <span class="font-sans text-[11px] truncate"
                  :class="i === index ? 'text-b-ink font-semibold' : 'text-b-ink2 font-medium'">
              {{ s.tag }}
            </span>
            <span v-if="i === index"
                  class="absolute inset-x-0 bottom-0 h-0.5 banner-prog"
                  :style="{ background: 'var(--brand-primary)' }" />
          </button>
        </div>

        <span class="font-mono text-[10.5px] text-b-muted tracking-wider">
          {{ slides[index].kind === 'tutorial' ? 'TUTORIAL' : 'PRODUCT' }}
        </span>
      </div>
    </div>
  </section>
</template>

<style scoped>
.banner-fade { animation: bf .5s ease both; }
.banner-prog { animation: bp 6.5s linear forwards; width: 0; }
@keyframes bf { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: none; } }
@keyframes bp { from { width: 0; } to { width: 100%; } }
</style>
```

> **Why not `v-carousel`?** Vuetify's carousel imposes its own indicators, arrows, and timing UI that don't match the Mainline look. We drive `index` ourselves and use CSS for fade. If you want, you *can* nest the slide content inside `<v-carousel hide-delimiters :show-arrows="false">` for keyboard nav, but the current approach is leaner.

---

## 7 · MediaSlot — `MediaSlot.vue`

Drag-drop image OR video target. Persists src + type to localStorage keyed by `id`. Empty state shows a striped placeholder (cool slate stripes for Mainline) + "Browse files…" button. Video files autoplay muted-looping with a small `▶ VIDEO · LOOP · MUTED` chip.

```vue
<script setup lang="ts">
import { ref, onMounted } from 'vue'

const props = defineProps<{
  id: string                  // unique slot key — required for persistence
  placeholder?: string
  height?: string | number    // default 100%
  tone?: 'cool' | 'warm'      // 'cool' for Mainline (default)
}>()

type Media = { type: 'image' | 'video'; src: string; name?: string }
const media = ref<Media | null>(null)
const drag  = ref(false)
const error = ref<string | null>(null)
const input = ref<HTMLInputElement | null>(null)

const key = () => 'media-slot:' + props.id

onMounted(() => {
  try {
    const raw = localStorage.getItem(key())
    if (raw) media.value = JSON.parse(raw)
  } catch {}
})

function persist (m: Media | null) {
  media.value = m
  try {
    if (m) localStorage.setItem(key(), JSON.stringify(m))
    else   localStorage.removeItem(key())
    error.value = null
  } catch {
    // Most commonly QuotaExceededError on large videos. Keep media in memory.
    error.value = 'too large to persist · still shown until reload'
  }
}

function handleFile (f?: File | null) {
  if (!f) return
  error.value = null
  const isImage = f.type.startsWith('image/')
  const isVideo = f.type.startsWith('video/')
  if (!isImage && !isVideo) { error.value = 'only image or video files'; return }
  const reader = new FileReader()
  reader.onload = () => persist({ type: isImage ? 'image' : 'video', src: reader.result as string, name: f.name })
  reader.readAsDataURL(f)
}

function onDrop (e: DragEvent) {
  e.preventDefault(); drag.value = false
  handleFile(e.dataTransfer?.files?.[0])
}
</script>

<template>
  <div class="relative w-full h-full overflow-hidden bg-[#111]"
        :style="{ height: typeof height === 'number' ? height + 'px' : (height || '100%') }"
        @dragover.prevent="drag = true"
        @dragleave="drag = false"
        @drop="onDrop">
    <input ref="input" type="file" accept="image/*,video/*" class="hidden"
            @change="handleFile(($event.target as HTMLInputElement).files?.[0])" />

    <!-- Empty state -->
    <template v-if="!media">
      <div class="absolute inset-0 flex flex-col items-center justify-center gap-2.5
                  font-mono text-[11px] uppercase tracking-wider text-b-muted
                  bg-[repeating-linear-gradient(135deg,#e9ecf0_0_14px,rgba(80,90,110,.08)_14px_16px)]"
            :class="drag ? 'outline outline-2 outline-dashed -outline-offset-8' : ''"
            :style="{ outlineColor: drag ? 'var(--brand-primary)' : 'transparent' }">
        <div class="text-[28px] leading-none opacity-50">⊕</div>
        <div class="text-center">{{ placeholder || 'drop image or video' }}</div>
        <button type="button" @click="input?.click()"
                class="mt-1 px-3 py-1.5 rounded-md bg-white/85 border border-black/10
                       font-mono text-[10.5px] tracking-wider">
          browse files…
        </button>
        <div class="text-[9.5px] opacity-60 tracking-wider">jpg · png · webp · mp4 · webm</div>
        <div v-if="error" class="absolute bottom-2.5 text-[10px] text-rose-700">{{ error }}</div>
      </div>
    </template>

    <!-- Filled state -->
    <template v-else>
      <img v-if="media.type === 'image'" :src="media.src" alt=""
            class="w-full h-full object-cover block" />
      <video v-else :src="media.src" autoplay loop muted playsinline
              class="w-full h-full object-cover block" />

      <div v-if="drag"
            class="absolute inset-0 bg-black/45 flex items-center justify-center
                   text-white font-mono text-xs uppercase tracking-wider">
        drop to replace
      </div>

      <div v-if="media.type === 'video'"
            class="absolute top-2.5 left-2.5 px-1.5 py-0.5 rounded-sm
                   bg-black/55 backdrop-blur text-white
                   font-mono text-[9.5px] tracking-wider font-semibold">
        ▶ VIDEO · LOOP · MUTED
      </div>

      <div class="absolute top-2.5 right-2.5 flex gap-1.5 opacity-0 hover-show transition-opacity">
        <button type="button" @click="input?.click()"
                class="px-2 py-1 rounded bg-black/55 text-white text-[11px] backdrop-blur">
          Replace
        </button>
        <button type="button" @click="persist(null)"
                class="px-2 py-1 rounded bg-black/55 text-white text-[11px] backdrop-blur">
          Clear
        </button>
      </div>
    </template>
  </div>
</template>

<style scoped>
.hover-show { pointer-events: none; }
.relative:hover > .hover-show { opacity: 1; pointer-events: auto; }
</style>
```

> **Storage policy** — videos as data-URLs blow past the typical 5 MB localStorage budget; that's why we surface the error and keep the media in memory. Production should swap the storage backend for IndexedDB (via Dexie or idb-keyval) — the public API of `MediaSlot` stays the same; only the persistence path changes.

---

## 8 · Hero — `HomeHero.vue`

Two-column grid (1.4fr / 380px) with **text on the left** and a **live instrument-cluster card on the right** (`LIVE · plant/b1/+` header → 2×2 grid of TEMPERATURE / PRESSURE / FLOW / LEVEL readouts → footer with topic + QoS). This panel is the signature Mainline visual — get it right.

```vue
<script setup lang="ts">
import IconArrow from '@/components/ui/IconArrow.vue'
import IconPen   from '@/components/ui/IconPen.vue'
import MonoKicker from '@/components/ui/MonoKicker.vue'
import { useTutorials } from '@/composables/useTutorials'
const { count } = useTutorials()

const cluster = [
  { l: 'TEMPERATURE', v: '72.4', u: '°C' },
  { l: 'PRESSURE',    v: '1.41', u: 'bar' },
  { l: 'FLOW',        v: '108',  u: 'L/min' },
  { l: 'LEVEL',       v: '64.0', u: '%' },
]
</script>

<template>
  <section class="bg-b-card border-b border-b-border">
    <div class="max-w-content mx-auto px-7 pt-16 pb-12
                grid grid-cols-[1.4fr_380px] gap-12 items-center">
      <div>
        <MonoKicker>
          <span class="inline-block w-[5px] h-[5px] rounded-full"
                :style="{ background: 'var(--brand-primary)' }" />
          internal · engineering library · since 2023
        </MonoKicker>

        <h1 class="display text-[52px] leading-[1.04] font-semibold mt-3.5 max-w-[720px]"
            style="text-wrap: balance;">
          The systems we run, taught by the engineers who maintain them.
        </h1>

        <p class="text-[16px] leading-[1.55] text-b-muted mt-4 max-w-[560px]">
          Interactive tutorials for Vue, IoT and platform engineering, with live broker data, runnable
          code, and the hardware to follow along — at internal cost.
        </p>

        <div class="mt-7 flex items-center gap-3 flex-wrap">
          <RouterLink to="/learn"
                      class="px-[18px] py-2.5 rounded-brand text-white text-[13.5px] font-semibold
                             no-underline inline-flex items-center gap-2"
                      :style="{ background: 'var(--brand-primary)' }">
            Browse {{ count }} tutorials <IconArrow />
          </RouterLink>
          <RouterLink to="/author"
                      class="px-[18px] py-2.5 rounded-brand bg-b-card text-b-ink text-[13.5px] font-semibold
                             border border-b-border no-underline inline-flex items-center gap-2">
            <IconPen /> Author
          </RouterLink>
          <RouterLink to="/shop"
                      class="px-[18px] py-2.5 rounded-brand bg-b-card text-b-ink text-[13.5px] font-semibold
                             border border-b-border no-underline">
            Shop hardware
          </RouterLink>
        </div>

        <!-- Resume strip -->
        <div class="mt-7 px-3.5 py-3 bg-b-surface border border-b-border rounded-brand
                    grid grid-cols-[auto_1fr_auto] items-center gap-3.5">
          <MonoKicker :style="{ color: 'var(--brand-primary)' }">
            <span class="inline-block w-[5px] h-[5px] rounded-full"
                  :style="{ background: 'var(--brand-primary)' }" />
            resume
          </MonoKicker>
          <div class="flex flex-col gap-1 min-w-0">
            <span class="display text-[13px] font-medium text-b-ink truncate">
              realtime-mqtt-vue3 · §02 setting up the broker connection
            </span>
            <div class="grid grid-cols-[1fr_auto] gap-2 items-center">
              <div class="h-[3px] bg-b-surface2">
                <div class="h-full" :style="{ width: '32%', background: 'var(--brand-primary)' }" />
              </div>
              <span class="font-mono text-[10.5px] text-b-muted">32%</span>
            </div>
          </div>
          <span class="inline-flex items-center gap-1.5 text-[12px] font-semibold"
                :style="{ color: 'var(--brand-primary)' }">
            continue <IconArrow />
          </span>
        </div>
      </div>

      <!-- Instrument cluster -->
      <div class="border border-b-border rounded-brand bg-b-surface overflow-hidden">
        <div class="px-3.5 py-2.5 bg-b-card border-b border-b-border flex items-center justify-between">
          <MonoKicker>
            <span class="inline-block w-[5px] h-[5px] rounded-full bg-emerald-500" />
            LIVE · plant/b1/+
          </MonoKicker>
          <span class="font-mono text-[10.5px] text-b-muted">1.2 Hz</span>
        </div>
        <div class="grid grid-cols-2 gap-px bg-b-border">
          <div v-for="g in cluster" :key="g.l" class="bg-b-card px-4 pt-3.5 pb-3">
            <MonoKicker :style="{ color: 'var(--b-faint)' }">{{ g.l }}</MonoKicker>
            <div class="flex items-baseline gap-1 mt-1.5">
              <span class="display text-[26px] font-semibold leading-none">{{ g.v }}</span>
              <span class="font-mono text-[11px] text-b-muted">{{ g.u }}</span>
            </div>
          </div>
        </div>
        <div class="px-3.5 py-2.5 border-t border-b-border grid grid-cols-2 gap-2.5
                    font-mono text-[10.5px] text-b-muted">
          <span>topic plant/b1/+</span>
          <span class="text-right">qos 1 · retained 4</span>
        </div>
      </div>
    </div>
  </section>
</template>
```

---

## 9 · Remaining sections — exact specs

Each section follows: section wrapper with the right band colour + border, a `max-w-content mx-auto px-7` container, content.

### `StatsBar.vue` — full-width 5-column band
- Background `bg-b-card`, border-bottom `border-b-border`.
- Container: **no horizontal padding outside of column padding** — `max-w-content mx-auto grid grid-cols-5`. Each column gets its own `py-[18px] px-5` and a `border-r border-b-border` except the last.
- Each cell: mono uppercase eyebrow, `display text-[26px] font-semibold leading-none` value, mono delta line in brand-primary.
- Cells (preserve order):
  - TUTORIALS · `count` · across 6 tracks
  - ACTIVE LEARNERS · 7D · `1,284` · +8.4% week
  - READING HOURS · M · `412` · +12h vs last
  - AUTHORS · `12` · 4 active this week
  - UPTIME · `99.98%` · broker · 46d 12h

### `FreshFromTheTeam.vue` — 4-up tutorial cards
- `max-w-content mx-auto px-7 pt-10 pb-4`.
- Heading row: kicker "just published" + `display text-[28px] font-semibold` "Fresh from the team", right-side mono link "all N →".
- Grid `grid-cols-4 gap-3`. Each card has:
  - 140-px cover image with a `TUT-001` mono chip overlay top-left
  - body padding 12/14, kicker `track · 22m`, `display text-[14.5px]` title, 2-line clamp body, mono `author · published` footer
- Source: `useTutorials().recent.slice(0,4)`.

### `TracksGrid.vue` — 6 cards in 3 cols
- `max-w-content mx-auto px-7 pt-10 pb-4`.
- Heading row: kicker "tracks · 6" + `display text-[28px] font-semibold` "Pick a path".
- Cards: padding 18, top row of mono brand-primary "TRACK · 01" + mono count chip on the right (`bg-b-surface2 px-1.5 py-px rounded-sm`), `display text-[19px]` track name, body description.
- Track list: `['Vue','IoT','Security','Pedagogy','Writing','Platform']`. Descriptions are in the prototype's track lookup — port them verbatim.

### `HardwareStrip.vue` — 4-up product band
- `bg-b-card`, top + bottom border. Container `py-8 px-7`.
- Heading row: kicker `● shop · pairs with tutorials` + `display text-[24px]` "Hardware on the shelf, at cost." + mono "open shop →" right.
- Grid `grid-cols-4 gap-2.5`. Each card on `bg-b-surface` with border + radius: a small 90-px thumb, kicker category, `display text-[13.5px]` name (single-line truncate), bottom row with mono price + mono `● in stock` indicator (emerald).
- SKUs: `TL-PCB-202`, `TL-MCU-001`, `TL-SEN-101`, `TL-PCB-201`.

### `ContributeBlock.vue` — slim final CTA
- `max-w-content mx-auto px-7 py-12 grid grid-cols-[1fr_320px] gap-10 items-center`.
- Left: kicker "contribute" → `display text-[28px] font-semibold` "The best tutorial on our stack is the one you haven't written yet." → muted body description.
- Right: small brand-primary `+ Start a tutorial` button + mono `authoring guide →` link below.

### `TheFooter.vue` — 5-column technical footer
- `bg-b-card`, `border-t border-b-border`. Container `max-w-content mx-auto px-7 pt-9 pb-5.5 grid grid-cols-[1.6fr_repeat(4,1fr)] gap-8`.
- Column 1: logo glyph + lowercase `techlearn` + `v3.2.0` chip; body "Internal engineering library. Self-hosted, single-org, built for our team — no SaaS, no telemetry."; status strip in a bordered surface card showing `● STATUS · operational` + mono `uptime 99.98%`.
- Columns 2–5: mono uppercase headings with `tracking-[.12em]` (note the **wider** tracking than nav kickers) + 5 link items, each prefixed with a faint `›` glyph in mono.
  - **LEARN** — Tutorials, Tracks, Quizzes, Authors, Changelog
  - **AUTHORING** — Builder, Block reference, Style guide, Submit, Workflow
  - **PLATFORM** — Status page, API reference, MQTT bridges, Assets, Theme
  - **HELP** — Shortcuts, Report bug, Contact admin, Privacy, Terms
- Bottom bar: `border-t border-b-border bg-b-surface`. Mono row reading
  `© 2025 techlearn · self-hosted · single-org · build a3f7c12 · last sync 4m`, right-aligned `privacy · terms · a11y · [EN]` (boxed locale chip).

---

## 10 · Mock data — `composables/useTutorials.ts`

```ts
export interface Tutorial {
  slug: string; title: string; track: string; mins: number; level: string;
  desc: string; author: string; published: string
}

const SAMPLE_TUTORIALS: Tutorial[] = [
  { slug: 'realtime-mqtt-vue3',     title: 'Building a Real-Time MQTT Dashboard with Vue 3',
    track: 'Vue · IoT', mins: 22, level: 'Intermediate',
    desc: 'Stream live broker data into reactive gauges and time-series charts using a single composable.',
    author: 'Priya Anand', published: 'Apr 12' },
  // …copy the full SAMPLE_TUTORIALS array from shared.jsx (22 items)
]

export function useTutorials () {
  return {
    all: SAMPLE_TUTORIALS,
    recent: SAMPLE_TUTORIALS.slice(0, 4),     // B uses 4 cards
    count: SAMPLE_TUTORIALS.length,
  }
}
```

`useShop.ts` uses the same pattern with `SHOP_PRODUCTS` from `shop-data.jsx`.

---

## 11 · Acceptance criteria

The page is **done** when **every** point below passes a side-by-side check against the prototype's `b-hom` artboard.

### Layout
- [ ] Page rails at `max-width: 1200px`, horizontal padding 28 px.
- [ ] Section vertical order: TopNav → Banner → Hero → StatsBar → FreshFromTheTeam → TracksGrid → HardwareStrip → ContributeBlock → Footer.
- [ ] Banner slide: `min-height: 440px`, grid `1fr minmax(0, 460px)` with **media on the left**, rounded `--brand-radius` (6 px).
- [ ] Hero: 2-column 1.4fr/380px, vertical padding 64/48.
- [ ] StatsBar: full-row 5-column grid with column dividers, no margins between cells.

### Typography
- [ ] Display headings use **Inter Tight**, weight 600, letter-spacing -0.02em, `ss01` + `cv11` enabled.
- [ ] Body sans uses `--brand-font` (Geist default).
- [ ] Mono metadata uses **JetBrains Mono**, 10.5–11 px, 0.06–0.08em letter-spacing, mostly **lowercase** for slugs/SKUs/statuses, **uppercase** for stat/section kickers.
- [ ] **No serif anywhere.**

### Colour
- [ ] All brand-primary instances reference the CSS var (so admin runtime theme changes ripple through).
- [ ] No hardcoded hex anywhere except inside `:root` and the Vuetify theme registration.
- [ ] Cool slate surfaces — pages and bands use the right `--b-surface` / `--b-surface-2` / `--b-card` token.

### Banner behaviour
- [ ] Auto-advances every 6.5 s, pauses on hover.
- [ ] Prev/next arrows wrap around.
- [ ] Slide chips are clickable and render mono `01 · TUTORIAL · slug` style; active one shows a brand-primary underline progress that animates 0 → 100% across the interval.
- [ ] Each slide's media slot **accepts both** image files (jpg/png/webp/gif) **and** video files (mp4/webm) via drag-drop **or** click-to-browse.
- [ ] Videos autoplay muted-looping and show the `▶ VIDEO · LOOP · MUTED` chip.
- [ ] Media persists per slide id across reloads (localStorage `media-slot:b-banner-N`).
- [ ] If a video exceeds the quota the user sees `too large to persist · still shown until reload`.

### Hero
- [ ] Live instrument cluster shows 4 cells with mono labels and `display` value/unit pairs.
- [ ] The `LIVE` dot is emerald, not brand-primary.
- [ ] The cluster footer reads `topic plant/b1/+` + `qos 1 · retained 4`.

### Accessibility
- [ ] All carousel buttons have `aria-label`s.
- [ ] All CTAs are `<a>` (RouterLink) or `<button>`, never divs.
- [ ] Tab order: nav → banner CTA → banner controls → hero CTAs → resume → cards → footer.
- [ ] Color-contrast AA on body text (`--b-ink-2` on `--b-surface`).

### Responsiveness
- [ ] At ≥ 1200 px viewport the page matches the artboard pixel-for-pixel.
- [ ] Below 900 px: banner stacks media-above-text, hero collapses to single column with the cluster moving below the headline, stats bar becomes a 2-column grid keeping the dividers visible only on the right edges.
- [ ] No horizontal scrollbar at any viewport ≥ 360 px.

---

## 12 · Things to **not** do

- Don't use Vuetify's `v-container` / `v-row` / `v-col` grid. Use Tailwind.
- Don't add icon fonts beyond a MDI fallback; we use inline SVG so the bundle stays small and icons inherit `currentColor`.
- Don't introduce a state library for this page — `ref` + `localStorage` is enough.
- Don't put hex codes outside the design-tokens file.
- Don't add filler sections (testimonials, partner logos, FAQ). The prototype is the spec.
- **Don't reach for serif fonts anywhere.** Mainline is sans-only with mono accents.

When you're done, run the page side-by-side with the prototype at 1280×900 and walk the acceptance checklist top to bottom. If a row doesn't pass, fix it before merging.
