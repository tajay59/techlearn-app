<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import { highlightCode, SHIKI_THEMES, DEFAULT_THEME } from '@/composables/useShiki'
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
  wrap?: boolean
}>()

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

const codeBg = ref('')

const hlLines = computed<number[]>(() => props.highlightLines ?? [])

const html = ref('')
const ready = ref(false)

let latest = 0
async function render() {
  const mine = ++latest
  const lang = (props.language || 'text').toLowerCase()
  const coloured = await highlightCode(props.code || '', lang, activeTheme.value, hlLines.value)
  if (mine !== latest) return // changed meanwhile
  html.value = coloured

  const match = html.value.match(/background-color:(#[0-9a-fA-F]{3,8}|[a-z]+)/)
  codeBg.value = match ? match[1] : ''

  ready.value = true
}

onMounted(render)
watch([() => props.code, () => props.language, activeTheme, hlLines], render)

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
    class="not-prose shiki-block overflow-hidden rounded-brand border border-(--code-line)"
    :class="isDark ? 'code-dark' : 'code-light'"
    :style="codeBg ? { '--code-panel': codeBg } : undefined"
  >
    <!-- ── Header bar ─────────────────────────────────────────────────────── -->
    <div
      class="flex min-h-10 items-center justify-between gap-3 border-b border-(--code-line) bg-(--code-panel) py-1 pr-2 pl-4 font-mono text-[12px]"
    >
      <!-- Left: filename or language, and a badge -->
      <div class="flex min-w-0 items-center gap-2">
        <span class="min-w-0 text-(--code-ink) wrap-anywhere">{{
          filename || language || 'code'
        }}</span>
        <span
          v-if="langBadge"
          class="shrink-0 rounded-chip bg-(--code-chip) px-1.5 py-0.5 text-(--code-muted)"
          >{{ langBadge }}</span
        >
      </div>

      <!-- Right: copy button only (theme selector is builder-only) -->
      <div v-if="showCopyButton" class="flex shrink-0 items-center font-sans">
        <button
          type="button"
          class="copy-btn"
          :aria-label="copied ? 'Code copied' : `Copy ${filename || 'code'}`"
          @click="copyCode"
        >
          <AppIcon :icon="copied ? 'check' : 'content_copy'" size="14" aria-hidden="true" />
          <span aria-hidden="true">{{ copied ? 'Copied!' : 'Copy' }}</span>
        </button>
        <span class="sr-only" role="status">{{ copied ? 'Code copied' : '' }}</span>
      </div>
    </div>

    <!-- ── Code area ──────────────────────────────────────────────────────── -->
    <div
      class="shiki-wrapper overflow-x-auto bg-(--code-panel)"
      :class="{ 'show-line-numbers': showLineNumbers, 'wrap-lines': wrap }"
      :style="{ '--line-height': lineHeight ?? 1.6 }"
      tabindex="0"
      role="region"
      :aria-label="`Code: ${filename || language || 'code'}`"
    >
      <!-- Loading skeleton -->
      <div v-if="!ready" class="space-y-1.5 px-4 py-3">
        <div
          v-for="i in 5"
          :key="i"
          class="h-3 animate-pulse rounded-chip bg-(--code-chip)"
          :style="`width: ${60 + ((i * 13) % 35)}%`"
        />
      </div>

      <!-- Shiki HTML -->
      <!-- eslint-disable-next-line vue/no-v-html -->
      <div v-else class="shiki-output" v-html="html" />
    </div>
  </div>
</template>

<style src="./code.css"></style>
