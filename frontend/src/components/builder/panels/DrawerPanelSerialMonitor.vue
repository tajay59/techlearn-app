<script setup lang="ts">
import { ref, computed } from 'vue'
import draggable from 'vuedraggable'
import type { AnyBlock } from '@/types/tutorial'
import type { SerialLine } from '@/types/blocks'
import { useBuilderStore } from '@/stores/builder'
import PanelContainerStyle from './PanelContainerStyle.vue'
import ChoiceBar from './parts/ChoiceBar.vue'
import SwitchRow from './parts/SwitchRow.vue'
import MoveButtons from './parts/MoveButtons.vue'
import { moved } from '@/utils/moved'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as Record<string, any>)

function update(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

const tab = ref('component')

// ── Lines ─────────────────────────────────────────────────────────────────────

const lines = ref<SerialLine[]>(JSON.parse(JSON.stringify(p.value.lines ?? [])))

function pushLines() {
  update('lines', JSON.parse(JSON.stringify(lines.value)))
}

function addLine() {
  lines.value.push({ id: crypto.randomUUID(), text: '', delay_ms: 0 })
  pushLines()
}

function move(i: number, by: -1 | 1) {
  lines.value = moved(lines.value, i, by)
  pushLines()
}

function removeLine(idx: number) {
  lines.value.splice(idx, 1)
  pushLines()
}

function updateLine(idx: number, field: keyof SerialLine, val: unknown) {
  ;(lines.value[idx] as any)[field] = val
  pushLines()
}

const LINE_COLOR_OPTIONS = [
  { label: 'Default', value: '' },
  { label: 'Red', value: '#f87171' },
  { label: 'Yellow', value: '#fbbf24' },
  { label: 'Cyan', value: '#22d3ee' },
  { label: 'Green', value: '#4ade80' },
]

// ── Bulk import ───────────────────────────────────────────────────────────────

const importText = ref('')
const showImport = ref(false)

function applyImport() {
  const raw = importText.value.trim()
  if (!raw) return
  const newLines: SerialLine[] = raw
    .split('\n')
    .map(t => ({ id: crypto.randomUUID(), text: t, delay_ms: 100 }))
  lines.value = newLines
  pushLines()
  importText.value = ''
  showImport.value = false
}

// ── Settings ──────────────────────────────────────────────────────────────────

const BAUD_OPTIONS = [300, 1200, 2400, 4800, 9600, 19200, 38400, 57600, 115200]

const HEIGHT_OPTIONS = [
  { label: '200px — Compact', value: '200px' },
  { label: '300px — Default', value: '300px' },
  { label: '400px — Tall', value: '400px' },
  { label: '500px — Extra', value: '500px' },
]

const THEME_OPTIONS = [
  { value: 'dark', label: 'Dark' },
  { value: 'light', label: 'Light' },
  { value: 'matrix', label: 'Matrix' },
] as const

const CURSOR_STYLE_OPTIONS = [
  { value: 'block', label: '█ Block' },
  { value: 'pipe', label: '| Pipe' },
] as const
</script>

<template>
  <VSheet class="flex flex-col h-full" color="transparent">
    <VTabs v-model="tab" density="compact" class="shrink-0 border-b border-b-border">
      <VTab value="component">Component</VTab>
      <VTab value="container">Container</VTab>
    </VTabs>

    <VTabsWindow v-model="tab" class="flex-1 overflow-y-auto">
      <!-- ══════════════════════════════════════════════
            COMPONENT TAB
      ══════════════════════════════════════════════ -->
      <VTabsWindowItem value="component">
        <VExpansionPanels multiple :model-value="[0, 1, 2]">
          <!-- ── Settings ─────────────────────────────────────────────────── -->
          <VExpansionPanel :value="0">
            <VExpansionPanelTitle>Settings</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3">
                <!-- Theme -->
                <div>
                  <div class="insp-label">Theme</div>
                  <ChoiceBar
                    label="Theme"
                    :model-value="(p.theme as string) ?? 'dark'"
                    :options="THEME_OPTIONS"
                    @update:model-value="v => update('theme', v)"
                  />
                </div>

                <!-- Baud rate -->
                <div>
                  <div class="insp-label">
                    Baud rate <span class="text-b-muted">(display only)</span>
                  </div>
                  <VSelect
                    aria-label="Baud rate"
                    :model-value="(p.baud_rate as number) ?? 9600"
                    :items="BAUD_OPTIONS"
                    density="compact"
                    hide-details
                    @update:model-value="v => update('baud_rate', Number(v))"
                  />
                </div>

                <!-- Height -->
                <div>
                  <div class="insp-label">Height</div>
                  <VSelect
                    aria-label="Height"
                    :model-value="(p.height as string) ?? '300px'"
                    :items="HEIGHT_OPTIONS"
                    item-title="label"
                    item-value="value"
                    density="compact"
                    hide-details
                    @update:model-value="v => update('height', v)"
                  />
                </div>

                <!-- Font size -->
                <div>
                  <div class="insp-label">Font size</div>
                  <VTextField
                    aria-label="Font size"
                    :model-value="(p.font_size as number) ?? 13"
                    type="number"
                    min="10"
                    max="20"
                    density="compact"
                    hide-details
                    @update:model-value="v => update('font_size', Number(v))"
                  />
                </div>

                <VDivider />

                <!-- Typewriter toggle -->
                <SwitchRow
                  label="Typewriter effect"
                  hint="Char-by-char vs whole-line"
                  :on="p.typewriter !== false"
                  @change="v => update('typewriter', v)"
                />

                <!-- Char delay (only when typewriter on) -->
                <template v-if="p.typewriter !== false">
                  <div>
                    <div class="flex items-center justify-between mb-1">
                      <div class="insp-label">Char delay</div>
                      <span class="text-[12px] text-b-muted font-mono"
                        >{{ (p.char_delay_ms as number) ?? 18 }}ms</span
                      >
                    </div>
                    <VSlider
                      aria-label="Char delay"
                      :model-value="(p.char_delay_ms as number) ?? 18"
                      min="1"
                      max="100"
                      step="1"
                      color="primary"
                      hide-details
                      density="compact"
                      @update:model-value="v => update('char_delay_ms', v)"
                    />
                  </div>
                </template>

                <!-- Line delay -->
                <div>
                  <div class="flex items-center justify-between mb-1">
                    <div class="insp-label">Line delay</div>
                    <span class="text-[12px] text-b-muted font-mono"
                      >{{ (p.line_delay_ms as number) ?? 80 }}ms</span
                    >
                  </div>
                  <VSlider
                    aria-label="Line delay"
                    :model-value="(p.line_delay_ms as number) ?? 80"
                    min="0"
                    max="500"
                    step="10"
                    color="primary"
                    hide-details
                    density="compact"
                    @update:model-value="v => update('line_delay_ms', v)"
                  />
                </div>

                <VDivider />

                <!-- Cursor style -->
                <div>
                  <div class="insp-label">Cursor style</div>
                  <ChoiceBar
                    label="Cursor style"
                    :model-value="(p.cursor_style as string) ?? 'block'"
                    :options="CURSOR_STYLE_OPTIONS"
                    @update:model-value="v => update('cursor_style', v)"
                  />
                </div>

                <VDivider />

                <!-- Flags -->
                <SwitchRow
                  label="Auto-play on load"
                  :on="!!p.auto_play"
                  @change="v => update('auto_play', v)"
                />
                <SwitchRow label="Loop replay" :on="!!p.loop" @change="v => update('loop', v)" />
                <SwitchRow
                  label="Show toolbar"
                  :on="p.show_toolbar !== false"
                  @change="v => update('show_toolbar', v)"
                />
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- ── Lines ─────────────────────────────────────────────────────── -->
          <VExpansionPanel :value="1">
            <VExpansionPanelTitle
              >Output lines<span class="insp-count">{{ lines.length }}</span></VExpansionPanelTitle
            >
            <div class="insp-actions">
              <button type="button" class="btn btn-sm" @click="addLine">Add</button>
            </div>
            <VExpansionPanelText>
              <div class="pb-2 space-y-2">
                <div
                  v-if="lines.length === 0"
                  class="text-[12px] text-b-muted text-center py-4 border border-dashed border-b-border rounded-brand"
                >
                  No lines yet — Add or paste below.
                </div>

                <draggable
                  v-else
                  v-model="lines"
                  item-key="id"
                  handle=".line-drag-handle"
                  animation="150"
                  class="space-y-1.5"
                  @end="pushLines"
                >
                  <template #item="{ element: line, index: idx }">
                    <div
                      class="flex items-start gap-1.5 rounded-brand border border-b-border bg-b-surface px-2 py-2"
                    >
                      <!-- Drag handle -->
                      <AppIcon
                        icon="drag_indicator"
                        size="15"
                        class="line-drag-handle cursor-grab text-b-muted select-none mt-1"
                      />

                      <div class="flex-1 min-w-0 space-y-1.5">
                        <!-- Text -->
                        <VTextField
                          aria-label="Output text"
                          :model-value="line.text"
                          density="compact"
                          hide-details
                          placeholder="Output text…"
                          class="bg-b-card font-mono text-xs"
                          @update:model-value="v => updateLine(idx, 'text', v)"
                        />

                        <!-- Delay + color row -->
                        <div class="flex items-center gap-2">
                          <div class="flex items-center gap-1 text-[12px] text-b-muted shrink-0">
                            <AppIcon icon="timer" class="text-[12px]" />
                            <VTextField
                              aria-label="Delay in milliseconds"
                              :model-value="line.delay_ms ?? 0"
                              type="number"
                              min="0"
                              max="5000"
                              density="compact"
                              variant="plain"
                              flat
                              hide-details
                              class="w-14 text-[12px] font-mono"
                              @update:model-value="v => updateLine(idx, 'delay_ms', Number(v))"
                            />
                            <span>ms</span>
                          </div>
                          <VSelect
                            aria-label="Colour"
                            :model-value="line.color ?? ''"
                            :items="LINE_COLOR_OPTIONS"
                            item-title="label"
                            item-value="value"
                            density="compact"
                            variant="plain"
                            flat
                            hide-details
                            class="text-[12px] min-w-0"
                            @update:model-value="v => updateLine(idx, 'color', v || undefined)"
                          />
                        </div>
                      </div>

                      <MoveButtons :index="idx" :count="lines.length" @move="by => move(idx, by)" />
                      <button
                        type="button"
                        class="insp-icon insp-remove"
                        title="Remove line"
                        aria-label="Remove line"
                        @click="removeLine(idx)"
                      >
                        <AppIcon icon="delete" size="16" />
                      </button>
                    </div>
                  </template>
                </draggable>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- ── Bulk import ────────────────────────────────────────────────── -->
          <VExpansionPanel :value="2">
            <VExpansionPanelTitle>
              <span class="flex items-center gap-1.5">
                <AppIcon icon="upload" class="text-[15px] text-b-muted" />
                Paste raw output
              </span>
            </VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-2">
                <p class="text-[12px] text-b-muted leading-relaxed">
                  Paste real serial output below. Each line becomes one entry with 100ms delay. This
                  <span class="font-semibold text-st-danger">replaces</span> existing lines.
                </p>
                <VTextarea
                  v-model="importText"
                  density="compact"
                  hide-details
                  rows="6"
                  placeholder="Initialising...&#10;Sensor ready.&#10;Temperature: 23.4°C&#10;Humidity: 61%"
                  class="font-mono text-xs"
                  style="
                    font-family: 'Fira Code', 'JetBrains Mono', ui-monospace, monospace;
                    font-size: 12px;
                  "
                />
                <button
                  type="button"
                  class="btn btn-sm w-full"
                  :disabled="!importText.trim()"
                  @click="applyImport"
                >
                  Import lines
                </button>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>
        </VExpansionPanels>
      </VTabsWindowItem>

      <!-- ══════════════════════════════════════════════
            CONTAINER TAB
      ══════════════════════════════════════════════ -->
      <VTabsWindowItem value="container">
        <PanelContainerStyle :block="block" />
      </VTabsWindowItem>
    </VTabsWindow>
  </VSheet>
</template>
