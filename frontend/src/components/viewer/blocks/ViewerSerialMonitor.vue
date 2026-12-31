<script setup lang="ts">
import { calmMotion } from '@/utils/calmMotion'
import { ref, computed, watch, onMounted, onUnmounted, nextTick } from 'vue'
import type { SerialLine } from '@/types/blocks'

const props = defineProps<{
  lines?: SerialLine[]
  baudRate?: number
  charDelayMs?: number
  lineDelayMs?: number
  typewriter?: boolean
  cursorStyle?: 'block' | 'pipe'
  loop?: boolean
  autoPlay?: boolean
  showToolbar?: boolean
  height?: string
  theme?: 'dark' | 'light' | 'matrix'
  fontSize?: number
}>()

// ── Theme ─────────────────────────────────────────────────────────────────────

// The looks an author may choose. A terminal keeps its own colours in both modes.
const THEMES = {
  dark: 'code-dark serial-dark',
  light: 'code-light',
  matrix: 'code-dark serial-matrix',
}

const look = computed(() => THEMES[props.theme ?? 'dark'] ?? THEMES.dark)

// ── Replay state machine ───────────────────────────────────────────────────────
// idle → playing → paused → done

type State = 'idle' | 'playing' | 'paused' | 'done'
const state = ref<State>('idle')

// displayLines: each entry is one rendered line with optional colour
interface DisplayLine {
  text: string
  color?: string
}
const displayLines = ref<DisplayLine[]>([])

// The terminal scroll container
const termRef = ref<HTMLElement | null>(null)

// Cancellation token: when flipped to true the async loops bail out
const cancelled = ref(false)

const charDelay = computed(() => props.charDelayMs ?? 18)
const lineDelay = computed(() => props.lineDelayMs ?? 80)
const calm = calmMotion()
const isTypewriter = computed(() => props.typewriter !== false && !calm)

function sleep(ms: number): Promise<void> {
  return new Promise(resolve => setTimeout(resolve, ms))
}

async function scrollBottom() {
  await nextTick()
  if (termRef.value) termRef.value.scrollTop = termRef.value.scrollHeight
}

// ── Cursor ────────────────────────────────────────────────────────────────────

const cursorVisible = ref(true)
let cursorTimer: ReturnType<typeof setInterval> | null = null

function startCursor() {
  cursorVisible.value = true
  if (calm) return
  cursorTimer = setInterval(() => {
    cursorVisible.value = !cursorVisible.value
  }, 500)
}
function stopCursor() {
  if (cursorTimer) {
    clearInterval(cursorTimer)
    cursorTimer = null
  }
  cursorVisible.value = false
}

const cursorChar = computed(() => ((props.cursorStyle ?? 'block') === 'block' ? '█' : '|'))

// ── Replay engine ─────────────────────────────────────────────────────────────

async function runReplay() {
  const src = props.lines ?? []
  if (!src.length) {
    state.value = 'done'
    return
  }

  for (const line of src) {
    if (cancelled.value) return

    // Inter-line pause
    const pause = line.delay_ms ?? lineDelay.value
    if (pause > 0) await sleep(pause)
    if (cancelled.value) return

    if (isTypewriter.value) {
      // Push an empty line entry, then grow it character by character
      displayLines.value.push({ text: '', color: line.color })
      const idx = displayLines.value.length - 1
      for (const ch of line.text) {
        if (cancelled.value) return
        displayLines.value[idx] = {
          ...displayLines.value[idx],
          text: displayLines.value[idx].text + ch,
        }
        await scrollBottom()
        await sleep(charDelay.value)
      }
    } else {
      displayLines.value.push({ text: line.text, color: line.color })
      await scrollBottom()
    }
  }

  if (cancelled.value) return

  if (props.loop && !calm) {
    displayLines.value.push({ text: '' })
    await scrollBottom()
    await sleep(600)
    if (!cancelled.value) await runReplay()
  } else {
    state.value = 'done'
    stopCursor()
  }
}

async function play() {
  if (state.value === 'playing') return
  cancelled.value = false
  state.value = 'playing'
  startCursor()
  await runReplay()
  // runReplay sets done/stopped itself; cursor already stopped on done
  if (state.value === 'playing') state.value = 'idle'
}

function pause() {
  cancelled.value = true
  state.value = 'paused'
  stopCursor()
}

function reset() {
  cancelled.value = true
  stopCursor()
  displayLines.value = []
  state.value = 'idle'
}

// ── Lifecycle ─────────────────────────────────────────────────────────────────

onMounted(() => {
  if (props.autoPlay) play()
})

onUnmounted(() => {
  cancelled.value = true
  stopCursor()
})

// Reset when lines prop changes (author edited content in builder)
watch(
  () => props.lines,
  () => {
    cancelled.value = true
    stopCursor()
    displayLines.value = []
    state.value = 'idle'
    if (props.autoPlay) setTimeout(play, 100)
  },
  { deep: true },
)

// ── Toolbar helpers ───────────────────────────────────────────────────────────

const BAUD_LABELS: Record<number, string> = {
  300: '300',
  1200: '1200',
  2400: '2400',
  4800: '4800',
  9600: '9600',
  19200: '19200',
  38400: '38400',
  57600: '57600',
  115200: '115200',
}

const baudLabel = computed(() => {
  const b = props.baudRate ?? 9600
  return (BAUD_LABELS[b] ?? String(b)) + ' baud'
})

const showBar = computed(() => props.showToolbar !== false)
</script>

<template>
  <div
    class="not-prose overflow-hidden rounded-brand border border-(--code-line) font-mono"
    :class="look"
  >
    <!-- ── Toolbar ──────────────────────────────────────────────────────────── -->
    <div
      v-if="showBar"
      class="flex min-h-10 flex-wrap items-center justify-between gap-x-3 gap-y-1 border-b border-(--code-line) bg-(--code-panel) py-1 pr-2 pl-4 text-[12px]"
    >
      <!-- Left: name and speed -->
      <div class="flex items-center gap-2">
        <span class="font-semibold text-(--code-ink)">Serial Monitor</span>
        <span class="rounded-chip bg-(--code-chip) px-1.5 py-0.5 text-(--code-muted)">{{
          baudLabel
        }}</span>
        <span
          v-if="state === 'done'"
          class="rounded-chip bg-(--code-chip) px-1.5 py-0.5 text-(--code-ink)"
          >DONE</span
        >
      </div>

      <!-- Right: controls -->
      <div class="flex items-center gap-1">
        <button
          v-if="state !== 'playing'"
          type="button"
          class="serial-btn font-semibold"
          :disabled="!(lines ?? []).length"
          @click="play"
        >
          <AppIcon icon="play_arrow" class="text-[13px]" />
          {{ state === 'paused' ? 'Resume' : 'Play' }}
        </button>
        <button v-else type="button" class="serial-btn" @click="pause">
          <AppIcon icon="pause" class="text-[13px]" />
          Pause
        </button>
        <button type="button" class="serial-btn" aria-label="Start over" @click="reset">
          <AppIcon icon="restart_alt" class="text-[13px]" />
        </button>
      </div>
    </div>

    <!-- ── Terminal body ────────────────────────────────────────────────────── -->
    <div
      ref="termRef"
      class="overflow-y-auto bg-(--code-panel) p-4 text-(--code-ink) select-text"
      :style="{
        height: height ?? '300px',
        fontSize: (fontSize ?? 13) + 'px',
        lineHeight: '1.6',
      }"
    >
      <!-- Empty state -->
      <div
        v-if="displayLines.length === 0 && state === 'idle'"
        class="h-full flex flex-col items-center justify-center gap-2 text-(--code-muted) select-none"
      >
        <AppIcon icon="terminal" size="28" />
        <span class="font-sans text-[13px]">
          {{ (lines ?? []).length ? 'Press Play to start' : 'No output configured' }}
        </span>
      </div>

      <!-- Output lines -->
      <div v-else>
        <div
          v-for="(line, i) in displayLines"
          :key="i"
          class="whitespace-pre-wrap break-all leading-relaxed"
          :style="{ color: line.color || undefined, minHeight: '1.6em' }"
        >
          {{ line.text
          }}<span v-if="i === displayLines.length - 1 && state === 'playing' && cursorVisible">{{
            cursorChar
          }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.serial-dark {
  --code-panel: #0d1117;
}
.serial-matrix {
  --code-panel: #000000;
  --code-line: #0b4d1c;
  --code-chip: #06290f;
  --code-ink: #00ff41;
  --code-muted: #00b32d;
}
.serial-btn {
  display: inline-flex;
  min-height: 30px;
  align-items: center;
  gap: 4px;
  padding: 4px 8px;
  border-radius: var(--chip-radius);
  color: var(--code-ink);
  font-family: var(--font-sans);
  font-size: 12.5px;
}
.serial-btn:hover:not(:disabled) {
  background-color: var(--code-chip);
}
.serial-btn:disabled {
  color: var(--code-muted);
  cursor: not-allowed;
}
.serial-btn:focus-visible {
  outline-color: var(--code-ink);
  outline-offset: -2px;
}
</style>
