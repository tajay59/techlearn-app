<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import { useShiki, highlight, SHIKI_THEMES, DEFAULT_THEME } from '@/composables/useShiki'
import type { BundledTheme } from 'shiki'

const props = defineProps<{
  code: string
  language?: string
  filename?: string
  lineNumbers?: boolean
  copyButton?: boolean
  theme?: string
  highlightLines?: number[]
  lineHeight?: number
}>()

const { getHighlighter } = useShiki()

const activeTheme = ref<BundledTheme>((props.theme as BundledTheme) || DEFAULT_THEME)
watch(
  () => props.theme,
  v => {
    if (v) activeTheme.value = v as BundledTheme
  },
)

const themeInfo = computed(
  () => SHIKI_THEMES.find(t => t.value === activeTheme.value) ?? SHIKI_THEMES[0],
)
const isDark = computed(() => themeInfo.value.dark)

// Background color extracted from Shiki's rendered <pre> so header matches code area exactly
const codeBg = ref('')

const hlLines = computed<number[]>(() => props.highlightLines ?? [])

const html = ref('')
const ready = ref(false)

async function render() {
  const h = await getHighlighter()
  const lang = (props.language || 'text').toLowerCase()
  html.value = highlight(h, props.code || '', lang, activeTheme.value, hlLines.value)

  // Extract the background-color from the <pre> Shiki inlines (e.g. style="background-color:#1e1e1e;...")
  const match = html.value.match(/background-color:(#[0-9a-fA-F]{3,8}|[a-z]+)/)
  codeBg.value = match ? match[1] : isDark.value ? '#1e1e1e' : '#ffffff'

  ready.value = true
}

onMounted(render)
watch([() => props.code, () => props.language, activeTheme, hlLines], render)

// Language badge — always show (no filename guard)
const langBadge = computed(() => {
  if (props.filename) {
    const ext = props.filename.split('.').pop()?.toUpperCase() || ''
    const map: Record<string, string> = {
      TS: 'TS',
      JS: 'JS',
      VUE: 'VUE',
      PY: 'PY',
      SH: 'SH',
      BASH: 'SH',
      YAML: 'YML',
      YML: 'YML',
      JSON: 'JSON',
      CSS: 'CSS',
      HTML: 'HTML',
      RS: 'RS',
      GO: 'GO',
      JAVA: 'JAVA',
      CPP: 'CPP',
      SQL: 'SQL',
      TOML: 'TOML',
      INI: 'INI',
      MD: 'MD',
      KT: 'KT',
      SWIFT: 'SWIFT',
      PHP: 'PHP',
      RB: 'RB',
      GQL: 'GQL',
    }
    return map[ext] || (props.language || '').slice(0, 6).toUpperCase()
  }
  return (props.language || '').slice(0, 6).toUpperCase()
})

const copied = ref(false)
async function copyCode() {
  await navigator.clipboard.writeText(props.code || '')
  copied.value = true
  setTimeout(() => {
    copied.value = false
  }, 2000)
}

const showLineNumbers = computed(() => props.lineNumbers !== false)
const showCopyButton = computed(() => props.copyButton !== false)
</script>

<template>
  <div
    class="rounded-xl overflow-hidden not-prose shiki-block"
    :style="{ border: isDark ? '1px solid #374151' : '1px solid #e5e7eb' }"
  >
    <!-- ── Header bar ─────────────────────────────────────────────────────── -->
    <div
      class="flex items-center justify-between px-4 py-2 border-b gap-3"
      :style="{
        backgroundColor: codeBg || (isDark ? '#1e1e1e' : '#ffffff'),
        borderBottomColor: isDark ? '#374151' : '#e5e7eb',
      }"
    >
      <!-- Left: bullet + filename/language + badge -->
      <div class="flex items-center gap-2 min-w-0">
        <span
          class="text-sm shrink-0 select-none"
          :style="{ color: isDark ? '#6b7280' : '#9ca3af' }"
          >•</span
        >
        <span
          class="text-xs font-mono truncate"
          :style="{ color: isDark ? '#d1d5db' : '#4b5563' }"
          >{{ filename || language || 'code' }}</span
        >
        <span
          v-if="langBadge"
          class="text-[10px] font-bold tracking-wide px-1.5 py-0.5 rounded shrink-0"
          :style="
            isDark
              ? { backgroundColor: '#374151', color: '#9ca3af' }
              : { backgroundColor: '#e5e7eb', color: '#4b5563' }
          "
          >{{ langBadge }}</span
        >
      </div>

      <!-- Right: copy button only (theme selector is builder-only) -->
      <div v-if="showCopyButton" class="flex items-center shrink-0">
        <button
          class="copy-btn text-xs flex items-center gap-1 transition-colors"
          :class="isDark ? 'copy-btn--dark' : 'copy-btn--light'"
          @click="copyCode"
        >
          <AppIcon :icon="copied ? 'check' : 'content_copy'" class="text-[14px]" />
          {{ copied ? 'Copied!' : 'Copy' }}
        </button>
      </div>
    </div>

    <!-- ── Code area ──────────────────────────────────────────────────────── -->
    <div
      class="overflow-x-auto shiki-wrapper"
      :class="showLineNumbers ? 'show-line-numbers' : ''"
      :style="{
        backgroundColor: codeBg || (isDark ? '#1e1e1e' : '#ffffff'),
        '--code-bg': codeBg || (isDark ? '#1e1e1e' : '#ffffff'),
        '--line-height': lineHeight ?? 1.65,
      }"
    >
      <!-- Loading skeleton -->
      <div v-if="!ready" class="px-4 py-3 space-y-1.5">
        <div
          v-for="i in 5"
          :key="i"
          class="h-3 rounded animate-pulse"
          :class="isDark ? 'bg-gray-700' : 'bg-gray-200'"
          :style="`width: ${60 + ((i * 13) % 35)}%`"
        />
      </div>

      <!-- Shiki HTML -->
      <!-- eslint-disable-next-line vue/no-v-html -->
      <div v-else class="shiki-output" v-html="html" />
    </div>
  </div>
</template>

<style>
/* ── Shiki container resets ──────────────────────────────────────────────────── */
.shiki-output pre {
  margin: 0;
  padding: 0.75rem 0;
  font-size: 0.8125rem;
  line-height: var(--line-height, 1.65);
  font-family: 'Fira Code', 'Cascadia Code', 'JetBrains Mono', ui-monospace, monospace;
  overflow-x: auto;
  /* Shiki inlines a background-color on <pre>; remove it so our wrapper color wins */
  background: transparent !important;
}

.shiki-output pre code {
  display: AnyBlock;
  width: max-content;
  min-width: 100%;
}

/* ── Line wrapper ────────────────────────────────────────────────────────────── */
.shiki-output .line {
  display: AnyBlock;
  padding: 0 1rem;
}

/* Empty lines collapse without content — give them a zero-width space so they
   inherit the pre's line-height naturally, same as every other line. */
.shiki-output .line:empty::after {
  content: '\200B';
  line-height: var(--line-height, 1.65);
}

/* ── Line highlight ──────────────────────────────────────────────────────────── */
.shiki-output .line[data-highlighted] {
  background-color: rgba(255, 255, 100, 0.1);
  border-left: 3px solid #f0d060;
  padding-left: calc(1rem - 3px); /* no-line-numbers case */
}

.show-line-numbers .shiki-output .line[data-highlighted] {
  padding-left: calc(4.5rem - 3px);
}

/* ── Line numbers via CSS counter ────────────────────────────────────────────── */
.show-line-numbers .shiki-output pre code {
  counter-reset: shiki-line;
}

.show-line-numbers .shiki-output .line {
  counter-increment: shiki-line;
  padding-left: 4.5rem; /* gutter width (3rem) + separator gap (1rem) + code indent (0.5rem) */
  position: relative;
}

.show-line-numbers .shiki-output .line::before {
  content: counter(shiki-line);
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 3rem;
  text-align: right;
  padding-right: 0.75rem;
  line-height: var(--line-height, 1.65);
  color: #4a5568;
  user-select: none;
  pointer-events: none;
  border-right: 1px solid rgba(255, 255, 255, 0.08);
  font-variant-numeric: tabular-nums;
  box-sizing: border-box;
}

/* Light theme line number colour */
.shiki-block:not([style*='#1e1e1e']) .show-line-numbers .shiki-output .line::before {
  color: #9ca3af;
  border-right-color: rgba(0, 0, 0, 0.08);
}

/* ── Scrollbar — track matches code background ───────────────────────────────── */
.shiki-wrapper::-webkit-scrollbar {
  height: 6px;
}
.shiki-wrapper::-webkit-scrollbar-track {
  background: var(--code-bg, #1e1e1e);
}
.shiki-wrapper::-webkit-scrollbar-thumb {
  background: rgba(128, 128, 128, 0.35);
  border-radius: var(--chip-radius);
}
.shiki-wrapper::-webkit-scrollbar-thumb:hover {
  background: rgba(128, 128, 128, 0.55);
}
/* Firefox */
.shiki-wrapper {
  scrollbar-color: rgba(128, 128, 128, 0.35) var(--code-bg, #1e1e1e);
  scrollbar-width: thin;
}

/* ── Copy button ─────────────────────────────────────────────────────────────── */
.copy-btn--dark {
  color: #6b7280;
}
.copy-btn--dark:hover {
  color: #f9fafb;
}
.copy-btn--light {
  color: #9ca3af;
}
.copy-btn--light:hover {
  color: #111827;
}

@keyframes pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.4;
  }
}
.animate-pulse {
  animation: pulse 1.5s ease-in-out infinite;
}
</style>
