<script setup lang="ts">
import { ref, computed } from 'vue'
import draggable from 'vuedraggable'
import type { AnyBlock } from '@/types/tutorial'
import type { SerialLine } from '@/types/blocks'
import { useBuilderStore } from '@/stores/builder'
import PanelContainerStyle from './PanelContainerStyle.vue'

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
</script>

<template>
  <VSheet class="flex flex-col h-full" color="transparent">
    <VTabs v-model="tab" density="compact" class="shrink-0 border-b border-gray-100">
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
              <div class="space-y-3 pb-2">
                <!-- Theme -->
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Theme</div>
                  <VBtnToggle
                    :model-value="(p.theme as string) ?? 'dark'"
                    mandatory
                    density="compact"
                    variant="outlined"
                    divided
                    rounded="lg"
                    class="w-full"
                    @update:model-value="v => update('theme', v)"
                  >
                    <VBtn value="dark" class="flex-1 text-xs">Dark</VBtn>
                    <VBtn value="light" class="flex-1 text-xs">Light</VBtn>
                    <VBtn value="matrix" class="flex-1 text-xs">Matrix</VBtn>
                  </VBtnToggle>
                </div>

                <!-- Baud rate -->
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">
                    Baud rate <span class="text-gray-400">(display only)</span>
                  </div>
                  <VSelect
                    :model-value="(p.baud_rate as number) ?? 9600"
                    :items="BAUD_OPTIONS"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('baud_rate', Number(v))"
                  />
                </div>

                <!-- Height -->
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Height</div>
                  <VSelect
                    :model-value="(p.height as string) ?? '300px'"
                    :items="HEIGHT_OPTIONS"
                    item-title="label"
                    item-value="value"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('height', v)"
                  />
                </div>

                <!-- Font size -->
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Font size</div>
                  <VTextField
                    :model-value="(p.font_size as number) ?? 13"
                    type="number"
                    min="10"
                    max="20"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('font_size', Number(v))"
                  />
                </div>

                <VDivider />

                <!-- Typewriter toggle -->
                <div class="flex items-center justify-between py-0.5">
                  <div>
                    <span class="text-[13px] text-gray-700">Typewriter effect</span>
                    <p class="text-[10px] text-gray-400">Char-by-char vs whole-line</p>
                  </div>
                  <VSwitch
                    :model-value="p.typewriter !== false"
                    density="compact"
                    hide-details
                    color="primary"
                    @update:model-value="v => update('typewriter', v)"
                    inset
                  />
                </div>

                <!-- Char delay (only when typewriter on) -->
                <template v-if="p.typewriter !== false">
                  <div>
                    <div class="flex items-center justify-between mb-1">
                      <div class="text-[11px] text-gray-500">Char delay</div>
                      <span class="text-[10px] text-gray-400 font-mono"
                        >{{ (p.char_delay_ms as number) ?? 18 }}ms</span
                      >
                    </div>
                    <VSlider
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
                    <div class="text-[11px] text-gray-500">Line delay</div>
                    <span class="text-[10px] text-gray-400 font-mono"
                      >{{ (p.line_delay_ms as number) ?? 80 }}ms</span
                    >
                  </div>
                  <VSlider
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
                  <div class="text-[11px] text-gray-500 mb-1">Cursor style</div>
                  <VBtnToggle
                    :model-value="(p.cursor_style as string) ?? 'block'"
                    mandatory
                    density="compact"
                    variant="outlined"
                    divided
                    rounded="lg"
                    class="w-full"
                    @update:model-value="v => update('cursor_style', v)"
                  >
                    <VBtn value="block" class="flex-1 text-xs font-mono">█ Block</VBtn>
                    <VBtn value="pipe" class="flex-1 text-xs font-mono">| Pipe</VBtn>
                  </VBtnToggle>
                </div>

                <VDivider />

                <!-- Flags -->
                <div class="flex items-center justify-between py-0.5">
                  <span class="text-[13px] text-gray-700">Auto-play on load</span>
                  <VSwitch
                    :model-value="!!p.auto_play"
                    density="compact"
                    hide-details
                    color="primary"
                    @update:model-value="v => update('auto_play', v)"
                    inset
                  />
                </div>
                <div class="flex items-center justify-between py-0.5">
                  <span class="text-[13px] text-gray-700">Loop replay</span>
                  <VSwitch
                    :model-value="!!p.loop"
                    density="compact"
                    hide-details
                    color="primary"
                    @update:model-value="v => update('loop', v)"
                    inset
                  />
                </div>
                <div class="flex items-center justify-between py-0.5">
                  <span class="text-[13px] text-gray-700">Show toolbar</span>
                  <VSwitch
                    :model-value="p.show_toolbar !== false"
                    density="compact"
                    hide-details
                    color="primary"
                    @update:model-value="v => update('show_toolbar', v)"
                    inset
                  />
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- ── Lines ─────────────────────────────────────────────────────── -->
          <VExpansionPanel :value="1">
            <VExpansionPanelTitle>
              <div class="flex items-center justify-between w-full pr-2">
                <span>
                  Output lines
                  <VChip size="x-small" class="ml-1.5" color="primary" variant="tonal">{{
                    lines.length
                  }}</VChip>
                </span>
                <VBtn size="x-small" variant="tonal" color="primary" @click.stop="addLine">
                  <AppIcon icon="add" class="text-[13px] mr-0.5" />Add
                </VBtn>
              </div>
            </VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="pb-2 space-y-2">
                <div
                  v-if="lines.length === 0"
                  class="text-[11px] text-gray-400 text-center py-4 border border-dashed border-gray-200 rounded-xl"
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
                      class="flex items-start gap-1.5 rounded-xl border border-gray-200 bg-gray-50 px-2 py-2"
                    >
                      <!-- Drag handle -->
                      <AppIcon
                        icon="drag_indicator"
                        size="15"
                        class="line-drag-handle cursor-grab text-gray-300 select-none mt-1"
                      />

                      <div class="flex-1 min-w-0 space-y-1.5">
                        <!-- Text -->
                        <VTextField
                          :model-value="line.text"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          placeholder="Output text…"
                          class="border rounded-lg border-neutral-300 overflow-hidden bg-white font-mono text-xs"
                          style="
                            font-family: 'Fira Code', 'JetBrains Mono', ui-monospace, monospace;
                          "
                          @update:model-value="v => updateLine(idx, 'text', v)"
                        />

                        <!-- Delay + color row -->
                        <div class="flex items-center gap-2">
                          <div class="flex items-center gap-1 text-[10px] text-gray-400 shrink-0">
                            <AppIcon icon="timer" class="text-[11px]" />
                            <VTextField
                              :model-value="line.delay_ms ?? 0"
                              type="number"
                              min="0"
                              max="5000"
                              density="compact"
                              variant="plain"
                              flat
                              hide-details
                              class="w-14 text-[11px] font-mono"
                              @update:model-value="v => updateLine(idx, 'delay_ms', Number(v))"
                            />
                            <span>ms</span>
                          </div>
                          <VSelect
                            :model-value="line.color ?? ''"
                            :items="LINE_COLOR_OPTIONS"
                            item-title="label"
                            item-value="value"
                            density="compact"
                            variant="plain"
                            flat
                            hide-details
                            class="text-[11px] min-w-0"
                            @update:model-value="v => updateLine(idx, 'color', v || undefined)"
                          />
                        </div>
                      </div>

                      <!-- Remove -->
                      <button
                        class="mt-1 p-0.5 rounded text-gray-300 hover:text-red-400 transition-colors shrink-0"
                        @click="removeLine(idx)"
                      >
                        <AppIcon icon="delete" size="15" />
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
                <AppIcon icon="upload" class="text-[15px] text-gray-400" />
                Paste raw output
              </span>
            </VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-2 pb-2">
                <p class="text-[11px] text-gray-400 leading-relaxed">
                  Paste real serial output below. Each line becomes one entry with 100ms delay. This
                  <span class="font-semibold text-red-400">replaces</span> existing lines.
                </p>
                <VTextarea
                  v-model="importText"
                  density="compact"
                  variant="solo-inverted"
                  flat
                  hide-details
                  rows="6"
                  placeholder="Initialising...&#10;Sensor ready.&#10;Temperature: 23.4°C&#10;Humidity: 61%"
                  class="border rounded-xl border-neutral-300 overflow-hidden font-mono text-xs"
                  style="
                    font-family: 'Fira Code', 'JetBrains Mono', ui-monospace, monospace;
                    font-size: 12px;
                  "
                />
                <VBtn
                  :disabled="!importText.trim()"
                  color="primary"
                  variant="tonal"
                  size="small"
                  class="w-full"
                  @click="applyImport"
                >
                  <AppIcon icon="check" class="text-[15px] mr-1" />
                  Import lines
                </VBtn>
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
