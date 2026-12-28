<script setup lang="ts">
import { ref, computed, watch, onMounted, nextTick, useId } from 'vue'
import gsap from 'gsap'
import { highlightCode, SHIKI_THEMES, DEFAULT_THEME } from '@/composables/useShiki'
import type { BundledTheme } from 'shiki'
import type { CodeAnnotation } from '@/types/blocks'

const props = defineProps<{
  code?: string
  language?: string
  filename?: string
  theme?: string
  lineNumbers?: boolean
  annotations?: CodeAnnotation[]
  annotationStyle?: 'inline' | 'sidebar'
  lineHeight?: number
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
const html = ref('')
const ready = ref(false)

const lh = computed(() => props.lineHeight ?? 1.65)
const isSidebar = computed(() => (props.annotationStyle ?? 'sidebar') === 'sidebar')

// Colours and line numbers go into a page-wide <style> below (lineStyles), so
// only #rrggbb colours (the builder's palette) and whole line numbers are used:
// anything else could add CSS rules for the whole page.
const HEX_COLOUR = /^#[0-9a-fA-F]{6}$/
function cleanAnnotation(a: CodeAnnotation): CodeAnnotation | null {
  const start = Number(a.line_start)
  if (!Number.isInteger(start) || start < 1) return null
  const end = a.line_end == null ? undefined : Number(a.line_end)
  return {
    ...a,
    line_start: start,
    line_end: end !== undefined && Number.isInteger(end) && end >= start ? end : undefined,
    color: HEX_COLOUR.test(String(a.color)) ? a.color : '#3b82f6',
  }
}

const sortedAnnotations = computed<CodeAnnotation[]>(() =>
  (props.annotations ?? [])
    .map(cleanAnnotation)
    .filter((a): a is CodeAnnotation => a !== null)
    .sort((a, b) => a.line_start - b.line_start),
)

let latest = 0
async function render() {
  const mine = ++latest
  const lang = (props.language || 'text').toLowerCase()
  const coloured = await highlightCode(props.code || '', lang, activeTheme.value)
  if (mine !== latest) return // changed meanwhile
  html.value = coloured
  const match = html.value.match(/background-color:(#[0-9a-fA-F]{3,8}|[a-z]+)/)
  codeBg.value = match ? match[1] : isDark.value ? '#1e1e1e' : '#ffffff'
  ready.value = true
}

onMounted(render)
watch([() => props.code, () => props.language, activeTheme], render)

// ── Active annotation state ───────────────────────────────────────────────────
const activeId = ref<string | null>(null)
const hoveredId = ref<string | null>(null)

// Refs for DOM elements
const cardEls = ref<HTMLElement[]>([])
const codeWrapEl = ref<HTMLElement | null>(null)

function setCardEl(idx: number, el: unknown) {
  if (cardEls.value && el instanceof HTMLElement) cardEls.value[idx] = el
}

// ── Inline tooltip ────────────────────────────────────────────────────────────
const tooltipAnn = ref<CodeAnnotation | null>(null)

// ── Step-through ──────────────────────────────────────────────────────────────
const stepIndex = ref(0)

function stepTo(idx: number) {
  if (!sortedAnnotations.value.length) return
  const clamped = Math.max(0, Math.min(idx, sortedAnnotations.value.length - 1))
  const prev = stepIndex.value
  stepIndex.value = clamped
  const ann = sortedAnnotations.value[clamped]
  focusAnnotation(ann.id, prev !== clamped)
}

function focusAnnotation(id: string, animate = true) {
  const prev = activeId.value
  activeId.value = id

  // Scroll card into view
  nextTick(() => {
    const card = cardEls.value[sortedAnnotations.value.findIndex(a => a.id === id)]
    if (card) {
      card.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
      if (animate) pulseCard(card)
    }
    // Flash code line
    const ann = sortedAnnotations.value.find(a => a.id === id)
    if (ann) flashLine(ann.line_start, ann.color)
  })

  // Step-through slide transition
  if (animate && prev && prev !== id && isSidebar.value) {
    const fromIdx = sortedAnnotations.value.findIndex(a => a.id === prev)
    const toIdx = sortedAnnotations.value.findIndex(a => a.id === id)
    const dir = toIdx > fromIdx ? 1 : -1
    nextTick(() => {
      const fromCard = cardEls.value[fromIdx]
      const toCard = cardEls.value[toIdx]
      if (fromCard)
        gsap.to(fromCard, { x: -20 * dir, opacity: 0.4, duration: 0.2, ease: 'power2.in' })
      if (toCard) {
        gsap.fromTo(
          toCard,
          { x: 24 * dir, opacity: 0 },
          { x: 0, opacity: 1, duration: 0.28, ease: 'power2.out', delay: 0.05 },
        )
      }
      // Reset fromCard after
      if (fromCard) gsap.to(fromCard, { x: 0, opacity: 1, duration: 0.2, delay: 0.3 })
    })
  }
}

function pulseCard(el: HTMLElement) {
  gsap.fromTo(
    el,
    { scale: 1 },
    { scale: 1.03, yoyo: true, repeat: 1, duration: 0.14, ease: 'power1.inOut' },
  )
}

function flashLine(lineNum: number, color: string) {
  if (!codeWrapEl.value) return
  const lineEl = codeWrapEl.value.querySelector(
    `.line[data-line="${lineNum}"]`,
  ) as HTMLElement | null
  if (!lineEl) return
  gsap.fromTo(
    lineEl,
    { backgroundColor: color + '55' },
    { backgroundColor: 'transparent', duration: 0.7, ease: 'power2.out' },
  )
}

// ── CSS injected line styles ──────────────────────────────────────────────────
// The <style> below applies to the whole page, so every rule starts with this
// block's own data-annotated attribute: two annotated-code blocks on one page
// don't colour each other's lines. Rules stop at the code's last line, so a
// line_end far past it can't make the browser build millions of rules.
const scope = useId()
const codeLineCount = computed(() => (props.code ?? '').split('\n').length)
const lineStyles = computed<string>(() => {
  if (!sortedAnnotations.value.length) return ''
  const root = `[data-annotated="${scope}"]`
  const rules: string[] = []
  const lastLine = (ann: CodeAnnotation) =>
    Math.min(ann.line_end ?? ann.line_start, codeLineCount.value)
  for (const ann of sortedAnnotations.value) {
    for (let l = ann.line_start; l <= lastLine(ann); l++) {
      rules.push(
        `${root} .annotated-code-block .line[data-line="${l}"] { border-left: 3px solid ${ann.color}; padding-left: calc(1rem - 3px); background: ${ann.color}18; }`,
      )
      if (props.lineNumbers !== false) {
        rules.push(
          `${root} .annotated-code-block.show-line-numbers .line[data-line="${l}"] { padding-left: calc(4.5rem - 3px); }`,
        )
      }
    }
  }
  // Active annotation gets brighter highlight
  if (activeId.value) {
    const active = sortedAnnotations.value.find(a => a.id === activeId.value)
    if (active) {
      for (let l = active.line_start; l <= lastLine(active); l++) {
        rules.push(
          `${root} .annotated-code-block .line[data-line="${l}"] { background: ${active.color}30 !important; border-left-width: 4px !important; }`,
        )
      }
    }
  }
  return rules.join('\n')
})

const showLineNumbers = computed(() => props.lineNumbers !== false)

// Sync stepIndex with activeId
watch(activeId, id => {
  if (id) {
    const idx = sortedAnnotations.value.findIndex(a => a.id === id)
    if (idx >= 0) stepIndex.value = idx
  }
})
</script>

<template>
  <div class="annotated-code-root not-prose @container" :data-annotated="scope">
    <!-- Dynamic line colour styles -->
    <!-- A <style> element, not a component: v-html is its CSS text. -->
    <!-- eslint-disable-next-line vue/no-v-text-v-html-on-component -->
    <component :is="'style'" v-if="lineStyles" v-html="lineStyles" />

    <!-- The notes stand beside the code when the block is wide enough for both
         (36rem), and under it when it isn't, as on a phone. -->
    <div :class="isSidebar ? 'flex flex-col gap-4 @xl:flex-row @xl:items-start' : 'block'">
      <!-- ── Code panel ─────────────────────────────────────────────────────── -->
      <div
        class="rounded-xl overflow-hidden shrink-0"
        :class="
          isSidebar && sortedAnnotations.length ? 'w-full @xl:w-auto @xl:flex-1 min-w-0' : 'w-full'
        "
        :style="{ border: isDark ? '1px solid #374151' : '1px solid #e5e7eb' }"
      >
        <!-- Header bar -->
        <div
          class="flex items-center px-4 py-2 border-b gap-3"
          :style="{
            backgroundColor: codeBg || (isDark ? '#1e1e1e' : '#ffffff'),
            borderBottomColor: isDark ? '#374151' : '#e5e7eb',
          }"
        >
          <div class="flex gap-1.5 shrink-0">
            <span class="w-3 h-3 rounded-full" style="background: #ef4444" />
            <span class="w-3 h-3 rounded-full" style="background: #f59e0b" />
            <span class="w-3 h-3 rounded-full" style="background: #22c55e" />
          </div>
          <span
            class="text-xs font-mono truncate flex-1"
            :style="{ color: isDark ? '#d1d5db' : '#4b5563' }"
          >
            {{ filename || language || 'code' }}
          </span>

          <!-- Step-through controls -->
          <div
            v-if="isSidebar && sortedAnnotations.length"
            class="flex items-center gap-1 shrink-0"
          >
            <VBtn
              size="x-small"
              variant="text"
              :disabled="stepIndex === 0"
              :style="{ color: isDark ? '#9ca3af' : '#6b7280' }"
              @click="stepTo(stepIndex - 1)"
            >
              <AppIcon icon="chevron_left" class="text-[14px]" />
            </VBtn>
            <span
              class="text-[11px] font-mono tabular-nums"
              :style="{ color: isDark ? '#d1d5db' : '#4b5563' }"
            >
              {{ activeId ? stepIndex + 1 : '–' }}/{{ sortedAnnotations.length }}
            </span>
            <VBtn
              size="x-small"
              variant="text"
              :disabled="stepIndex === sortedAnnotations.length - 1 && !!activeId"
              :style="{ color: isDark ? '#9ca3af' : '#6b7280' }"
              @click="stepTo(activeId ? stepIndex + 1 : 0)"
            >
              <AppIcon icon="chevron_right" class="text-[14px]" />
            </VBtn>
          </div>

          <VChip
            v-else-if="sortedAnnotations.length"
            size="x-small"
            class="shrink-0"
            variant="tonal"
          >
            {{ sortedAnnotations.length }} annotation{{ sortedAnnotations.length !== 1 ? 's' : '' }}
          </VChip>
        </div>

        <!-- Code area -->
        <div
          ref="codeWrapEl"
          class="overflow-x-auto shiki-wrapper annotated-code-block"
          :class="showLineNumbers ? 'show-line-numbers' : ''"
          :style="{
            backgroundColor: codeBg || (isDark ? '#1e1e1e' : '#ffffff'),
            '--code-bg': codeBg || (isDark ? '#1e1e1e' : '#ffffff'),
            '--line-height': lh,
          }"
        >
          <div v-if="!ready" class="px-4 py-3 space-y-1.5">
            <div
              v-for="i in 6"
              :key="i"
              class="h-3 rounded animate-pulse"
              :class="isDark ? 'bg-gray-700' : 'bg-gray-200'"
              :style="`width: ${55 + ((i * 17) % 40)}%`"
            />
          </div>

          <div v-else class="relative">
            <!-- eslint-disable-next-line vue/no-v-html -->
            <div class="shiki-output" v-html="html" />

            <!-- Inline annotation pills -->
            <template v-if="!isSidebar && ready">
              <div
                v-for="ann in sortedAnnotations"
                :key="ann.id"
                class="absolute right-3 pointer-events-auto z-10"
                :style="{
                  top: `calc(0.75rem + ${(ann.line_start - 1) * lh * 0.8125}rem + ${lh * 0.8125 * 0.1}rem)`,
                }"
              >
                <div
                  class="relative group/pill"
                  @mouseenter="tooltipAnn = ann"
                  @mouseleave="tooltipAnn = null"
                >
                  <span
                    class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-semibold cursor-default select-none shadow-sm transition-transform hover:scale-105"
                    :style="{ backgroundColor: ann.color, color: '#fff' }"
                  >
                    <AppIcon icon="label" class="text-[10px]" />
                    {{ ann.label }}
                  </span>
                  <div
                    v-if="tooltipAnn?.id === ann.id && ann.description"
                    class="absolute right-0 top-full mt-1.5 z-20 w-52 rounded-xl shadow-xl border text-[11px] px-3 py-2 leading-relaxed"
                    :style="{
                      backgroundColor: isDark ? '#1f2937' : '#fff',
                      borderColor: isDark ? '#374151' : '#e5e7eb',
                      color: isDark ? '#d1d5db' : '#374151',
                    }"
                  >
                    <p class="font-semibold mb-0.5" :style="{ color: ann.color }">
                      {{ ann.label }}
                    </p>
                    {{ ann.description }}
                  </div>
                </div>
              </div>
            </template>
          </div>
        </div>
      </div>

      <!-- ── Sidebar annotation cards ──────────────────────────────────────── -->
      <div
        v-if="isSidebar && sortedAnnotations.length"
        class="shrink-0 w-full @xl:w-56 space-y-2 self-stretch"
      >
        <div
          v-for="(ann, idx) in sortedAnnotations"
          :key="ann.id"
          :ref="el => setCardEl(idx, el)"
          class="relative rounded-xl border px-3 py-2.5 cursor-pointer transition-colors duration-150 select-none overflow-hidden"
          :style="{
            borderColor:
              activeId === ann.id
                ? ann.color
                : hoveredId === ann.id
                  ? ann.color + '88'
                  : isDark
                    ? '#374151'
                    : '#e5e7eb',
            backgroundColor:
              activeId === ann.id
                ? ann.color + '1e'
                : hoveredId === ann.id
                  ? ann.color + '0d'
                  : isDark
                    ? '#111827'
                    : '#fff',
            boxShadow:
              activeId === ann.id
                ? `0 0 0 1px ${ann.color}40, 0 4px 12px ${ann.color}20`
                : hoveredId === ann.id
                  ? '0 2px 8px rgba(0,0,0,0.08)'
                  : '0 1px 3px rgba(0,0,0,0.06)',
          }"
          @mouseenter="hoveredId = ann.id"
          @mouseleave="hoveredId = null"
          @click="focusAnnotation(ann.id)"
        >
          <!-- Colored left accent bar -->
          <div
            class="absolute left-0 top-2 bottom-2 w-0.5 rounded-full transition-all duration-200"
            :style="{
              backgroundColor: ann.color,
              opacity: activeId === ann.id ? 1 : 0.4,
              width: activeId === ann.id ? '3px' : '2px',
            }"
          />

          <div class="flex items-center gap-1.5 mb-1.5 pl-2">
            <!-- Colored dot badge with number -->
            <span
              class="w-5 h-5 rounded-full text-[9px] font-bold flex items-center justify-center shrink-0 text-white shadow-sm"
              :style="{ backgroundColor: ann.color }"
              >{{ idx + 1 }}</span
            >
            <!-- Line range badge -->
            <span
              class="text-[9px] font-mono px-1.5 py-0.5 rounded-md"
              :style="{
                backgroundColor: ann.color + '22',
                color: ann.color,
              }"
            >
              L{{ ann.line_start
              }}{{ ann.line_end && ann.line_end !== ann.line_start ? `–${ann.line_end}` : '' }}
            </span>
          </div>

          <p
            class="text-[12px] font-semibold leading-snug mb-1 pl-2"
            :style="{ color: isDark ? '#f3f4f6' : '#111827', opacity: 1 }"
          >
            {{ ann.label }}
          </p>
          <p
            v-if="ann.description"
            class="text-[11px] leading-relaxed pl-2"
            :style="{ color: isDark ? '#9ca3af' : '#4b5563', opacity: 1 }"
          >
            {{ ann.description }}
          </p>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.annotated-code-root {
  position: relative;
}

.annotated-code-root :deep(.shiki-output) pre {
  margin: 0;
  padding: 0.75rem 0;
  font-size: 0.8125rem;
  line-height: var(--line-height, 1.65);
  font-family: 'Fira Code', 'Cascadia Code', 'JetBrains Mono', ui-monospace, monospace;
  overflow-x: auto;
  background: transparent !important;
}
.annotated-code-root :deep(.shiki-output) pre code {
  display: block;
  width: max-content;
  min-width: 100%;
}
.annotated-code-root :deep(.shiki-output) .line {
  display: block;
  padding: 0 1rem;
  transition:
    background 0.2s,
    border-left-width 0.15s;
}
.annotated-code-root :deep(.shiki-output) .line:empty::after {
  content: '\200B';
  line-height: var(--line-height, 1.65);
}

/* Line numbers */
.annotated-code-root :deep(.show-line-numbers .shiki-output) pre code {
  counter-reset: shiki-line;
}
.annotated-code-root :deep(.show-line-numbers .shiki-output) .line {
  counter-increment: shiki-line;
  padding-left: 4.5rem;
  position: relative;
}
.annotated-code-root :deep(.show-line-numbers .shiki-output) .line::before {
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
</style>
