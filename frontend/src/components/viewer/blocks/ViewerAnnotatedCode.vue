<script setup lang="ts">
import { calmMotion } from '@/utils/calmMotion'
import { textOn } from '@/utils/cssColour'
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
    color: HEX_COLOUR.test(String(a.color)) ? a.color : '#1f5fcc',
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
  codeBg.value = match ? match[1] : ''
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

const calm = calmMotion()

function focusAnnotation(id: string, animate = true) {
  const prev = activeId.value
  activeId.value = id

  // Scroll card into view
  nextTick(() => {
    const card = cardEls.value[sortedAnnotations.value.findIndex(a => a.id === id)]
    if (card) {
      card.scrollIntoView({ behavior: calm ? 'auto' : 'smooth', block: 'nearest' })
      if (animate && !calm) pulseCard(card)
    }
    // Flash code line
    const ann = sortedAnnotations.value.find(a => a.id === id)
    if (ann) flashLine(ann.line_start, ann.color)
  })

  // Step-through slide transition
  if (animate && !calm && prev && prev !== id && isSidebar.value) {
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
        class="shrink-0 overflow-hidden rounded-brand border border-(--code-line)"
        :class="[
          isDark ? 'code-dark' : 'code-light',
          isSidebar && sortedAnnotations.length ? 'w-full @xl:w-auto @xl:flex-1 min-w-0' : 'w-full',
        ]"
        :style="codeBg ? { '--code-panel': codeBg } : undefined"
      >
        <!-- Header bar -->
        <div
          class="flex min-h-10 items-center gap-3 border-b border-(--code-line) bg-(--code-panel) py-1 pr-2 pl-4 font-mono text-[12px]"
        >
          <span class="min-w-0 flex-1 truncate text-(--code-ink)">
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
              class="text-(--code-ink)"
              aria-label="Previous note"
              :disabled="stepIndex === 0"
              @click="stepTo(stepIndex - 1)"
            >
              <AppIcon icon="chevron_left" class="text-[14px]" />
            </VBtn>
            <span class="tabular-nums text-(--code-muted)">
              {{ activeId ? stepIndex + 1 : '–' }}/{{ sortedAnnotations.length }}
            </span>
            <VBtn
              size="x-small"
              variant="text"
              class="text-(--code-ink)"
              aria-label="Next note"
              :disabled="stepIndex === sortedAnnotations.length - 1 && !!activeId"
              @click="stepTo(activeId ? stepIndex + 1 : 0)"
            >
              <AppIcon icon="chevron_right" class="text-[14px]" />
            </VBtn>
          </div>

          <VChip
            v-else-if="sortedAnnotations.length"
            size="x-small"
            class="shrink-0 text-(--code-ink)"
            variant="tonal"
          >
            {{ sortedAnnotations.length }} annotation{{ sortedAnnotations.length !== 1 ? 's' : '' }}
          </VChip>
        </div>

        <!-- Code area -->
        <div
          ref="codeWrapEl"
          class="annotated-code-block shiki-wrapper overflow-x-auto bg-(--code-panel)"
          :class="showLineNumbers ? 'show-line-numbers' : ''"
          :style="{ '--line-height': lh }"
          tabindex="0"
          role="region"
          :aria-label="`Code: ${filename || language || 'code'}`"
        >
          <div v-if="!ready" class="px-4 py-3 space-y-1.5">
            <div
              v-for="i in 6"
              :key="i"
              class="h-3 animate-pulse rounded-chip bg-(--code-chip)"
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
                  top: `calc(0.75rem + ${(ann.line_start - 1) * lh * 0.84375}rem + ${lh * 0.84375 * 0.1}rem)`,
                }"
              >
                <div
                  class="relative group/pill"
                  @mouseenter="tooltipAnn = ann"
                  @mouseleave="tooltipAnn = null"
                >
                  <span
                    class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[12px] font-semibold cursor-default select-none transition-transform hover:scale-105"
                    :style="{ backgroundColor: ann.color, color: textOn(ann.color, 'white') }"
                  >
                    <AppIcon icon="label" class="text-[12px]" />
                    {{ ann.label }}
                  </span>
                  <div
                    v-if="tooltipAnn?.id === ann.id && ann.description"
                    class="absolute right-0 top-full mt-1.5 z-20 w-52 rounded-brand border border-(--code-line) bg-(--code-panel) px-3 py-2 font-sans text-[13px] leading-relaxed text-(--code-ink) shadow-xl"
                  >
                    <p class="mb-0.5 font-semibold">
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
          class="cursor-pointer select-none rounded-brand border bg-b-card px-3.5 py-3 transition-colors"
          :style="{
            borderColor:
              activeId === ann.id || hoveredId === ann.id ? ann.color : 'var(--b-border)',
          }"
          @mouseenter="hoveredId = ann.id"
          @mouseleave="hoveredId = null"
          @click="focusAnnotation(ann.id)"
        >
          <div class="mb-1.5 flex items-center gap-2">
            <span
              class="grid size-5 shrink-0 place-items-center rounded-full font-mono text-[12px] font-semibold"
              :style="{ backgroundColor: ann.color, color: textOn(ann.color, 'white') }"
              >{{ idx + 1 }}</span
            >
            <span class="font-mono text-[12px] text-b-muted">
              L{{ ann.line_start
              }}{{ ann.line_end && ann.line_end !== ann.line_start ? `–${ann.line_end}` : '' }}
            </span>
          </div>

          <p class="text-[14px] font-semibold leading-snug text-b-ink">{{ ann.label }}</p>
          <p v-if="ann.description" class="mt-1 text-[13px] leading-relaxed text-b-ink2">
            {{ ann.description }}
          </p>
        </div>
      </div>
    </div>
  </div>
</template>

<style src="./code.css"></style>
<style scoped>
.annotated-code-root :deep(.shiki-output) .line {
  transition: background 0.2s;
}
</style>
