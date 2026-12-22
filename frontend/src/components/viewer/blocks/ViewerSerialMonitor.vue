<script setup lang="ts">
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

const THEMES = {
  dark: {
    bg: '#0d1117',
    surface: '#161b22',
    border: '#30363d',
    text: '#e6edf3',
    dim: '#8b949e',
    accent: '#58a6ff',
    toolbar: '#161b22',
  },
  light: {
    bg: '#f6f8fa',
    surface: '#ffffff',
    border: '#d0d7de',
    text: '#1f2328',
    dim: '#656d76',
    accent: '#0969da',
    toolbar: '#f6f8fa',
  },
  matrix: {
    bg: '#000000',
    surface: '#0a0a0a',
    border: '#003300',
    text: '#00ff41',
    dim: '#007a1e',
    accent: '#00ff41',
    toolbar: '#0a0a0a',
  },
}

const th = computed(() => THEMES[props.theme ?? 'dark'])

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
const isTypewriter = computed(() => props.typewriter !== false)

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

  if (props.loop) {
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
    class="rounded-xl overflow-hidden not-prose"
    :style="{
      border: `1px solid ${th.border}`,
      fontFamily: `'Fira Code','Cascadia Code','JetBrains Mono',ui-monospace,monospace`,
    }"
  >
    <!-- ── Toolbar ──────────────────────────────────────────────────────────── -->
    <div
      v-if="showBar"
      class="flex items-center justify-between px-4 py-2 border-b gap-3"
      :style="{ backgroundColor: th.toolbar, borderBottomColor: th.border }"
    >
      <!-- Left: dot + label -->
      <div class="flex items-center gap-2">
        <span class="text-sm select-none" :style="{ color: th.dim }">●</span>
        <span class="text-xs font-semibold" :style="{ color: th.text }">Serial Monitor</span>
        <span
          class="text-[11px] px-1.5 py-0.5 rounded font-mono"
          :style="{ backgroundColor: th.border, color: th.dim }"
          >{{ baudLabel }}</span
        >
        <span
          v-if="state === 'done'"
          class="text-[11px] px-1.5 py-0.5 rounded font-mono"
          :style="{ backgroundColor: th.border, color: th.accent }"
          >DONE</span
        >
      </div>

      <!-- Right: controls -->
      <div class="flex items-center gap-1">
        <button
          v-if="state !== 'playing'"
          class="flex items-center gap-1 text-[11px] px-2 py-1 rounded transition-colors"
          :style="{ color: th.accent, backgroundColor: th.accent + '20' }"
          :disabled="!(lines ?? []).length"
          @click="play"
        >
          <AppIcon icon="play_arrow" class="text-[13px]" />
          {{ state === 'paused' ? 'Resume' : 'Play' }}
        </button>
        <button
          v-else
          class="flex items-center gap-1 text-[11px] px-2 py-1 rounded transition-colors"
          :style="{ color: th.dim, backgroundColor: th.border + '80' }"
          @click="pause"
        >
          <AppIcon icon="pause" class="text-[13px]" />
          Pause
        </button>
        <button
          class="flex items-center gap-1 text-[11px] px-2 py-1 rounded transition-colors"
          :style="{ color: th.dim, backgroundColor: th.border + '80' }"
          @click="reset"
        >
          <AppIcon icon="restart_alt" class="text-[13px]" />
        </button>
      </div>
    </div>

    <!-- ── Terminal body ────────────────────────────────────────────────────── -->
    <div
      ref="termRef"
      class="overflow-y-auto p-4 select-text"
      :style="{
        backgroundColor: th.bg,
        height: height ?? '300px',
        fontSize: (fontSize ?? 13) + 'px',
        lineHeight: '1.6',
      }"
    >
      <!-- Empty state -->
      <div
        v-if="displayLines.length === 0 && state === 'idle'"
        class="h-full flex flex-col items-center justify-center gap-2 select-none"
        :style="{ color: th.dim }"
      >
        <AppIcon icon="terminal" class="text-3xl" style="{ color: th.border }" />
        <span class="text-[11px]">
          {{ (lines ?? []).length ? 'Press Play to start' : 'No output configured' }}
        </span>
      </div>

      <!-- Output lines -->
      <div v-else>
        <div
          v-for="(line, i) in displayLines"
          :key="i"
          class="whitespace-pre-wrap break-all leading-relaxed"
          :style="{ color: line.color || th.text, minHeight: '1.6em' }"
        >
          {{ line.text
          }}<span
            v-if="i === displayLines.length - 1 && state === 'playing' && cursorVisible"
            :style="{ color: th.accent }"
            >{{ cursorChar }}</span
          >
        </div>
      </div>
    </div>
  </div>
</template>
