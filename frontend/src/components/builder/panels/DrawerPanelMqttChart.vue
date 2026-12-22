<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import PanelContainerStyle from './PanelContainerStyle.vue'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as Record<string, any>)
function update(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

const tab = ref<'component' | 'container'>('component')
const openSections = ref(['connection', 'data', 'display'])

// ── Multi-series ────────────────────────────────────────────────────────────
const multiMode = computed(() => Array.isArray(p.value.topics) && p.value.topics.length > 0)

function topics(): { topic: string; label: string; color: string }[] {
  return Array.isArray(p.value.topics) ? p.value.topics : []
}

function setMultiMode(on: boolean) {
  if (on) {
    // Migrate single topic into the array
    const existing = p.value.topic
      ? [{ topic: p.value.topic, label: '', color: '#1a73e8' }]
      : [{ topic: '', label: '', color: '#1a73e8' }]
    update('topics', existing)
    update('topic', undefined)
  } else {
    // Migrate first series back to single topic
    const first = topics()[0]
    update('topic', first?.topic ?? '')
    update('topics', undefined)
  }
}

function addSeries() {
  update('topics', [...topics(), { topic: '', label: '', color: '#3b82f6' }])
}

function removeSeries(i: number) {
  update(
    'topics',
    topics().filter((_, idx) => idx !== i),
  )
}

function updateSeries(i: number, key: 'topic' | 'label' | 'color', value: string) {
  const list = topics().map((s, idx) => (idx === i ? { ...s, [key]: value } : s))
  update('topics', list)
}

// ── Thresholds ───────────────────────────────────────────────────────────────
const newThreshold = ref({ value: '', color: '#ef4444', label: '' })

function thresholds(): { value: number; color: string; label: string }[] {
  return Array.isArray(p.value.thresholds) ? p.value.thresholds : []
}

function addThreshold() {
  const v = Number(newThreshold.value.value)
  if (isNaN(v)) return
  update('thresholds', [
    ...thresholds(),
    { value: v, color: newThreshold.value.color, label: newThreshold.value.label },
  ])
  newThreshold.value = { value: '', color: '#ef4444', label: '' }
}

function removeThreshold(i: number) {
  update(
    'thresholds',
    thresholds().filter((_, idx) => idx !== i),
  )
}

const QOS_OPTIONS = [
  { value: 0, label: 'QoS 0 — At most once' },
  { value: 1, label: 'QoS 1 — At least once' },
  { value: 2, label: 'QoS 2 — Exactly once' },
]

const CHART_TYPES = [
  { value: 'line', icon: 'show_chart', label: 'Line' },
  { value: 'bar', icon: 'bar_chart', label: 'Bar' },
  { value: 'area', icon: 'area_chart', label: 'Area' },
]
</script>

<template>
  <VSheet>
    <VTabs v-model="tab" color="primary">
      <VTab value="component">Component</VTab>
      <VTab value="container">Container</VTab>
    </VTabs>
    <VDivider />

    <VTabsWindow v-model="tab">
      <!-- ══ COMPONENT TAB ══════════════════════════════════════════════════════ -->
      <VTabsWindowItem value="component">
        <VSheet>
          <VExpansionPanels v-model="openSections" multiple>
            <!-- Connection -->
            <VExpansionPanel value="connection">
              <VExpansionPanelTitle class="text-sm font-medium">Connection</VExpansionPanelTitle>
              <VExpansionPanelText>
                <div class="space-y-4 px-1 pb-3 pt-1">
                  <div>
                    <div class="text-[11px] text-gray-500 mb-1">Broker ID</div>
                    <VTextField
                      :model-value="p.brokerId ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      class="border rounded-xl border-neutral-300 overflow-hidden font-mono"
                      placeholder="broker-uuid"
                      @update:model-value="v => update('brokerId', v)"
                    />
                  </div>

                  <div>
                    <div class="text-[11px] text-gray-500 mb-1">QoS</div>
                    <VSelect
                      :model-value="p.qos ?? 0"
                      :items="QOS_OPTIONS"
                      item-title="label"
                      item-value="value"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      class="border rounded-xl border-neutral-300 overflow-hidden"
                      @update:model-value="v => update('qos', Number(v))"
                    />
                  </div>
                </div>
              </VExpansionPanelText>
            </VExpansionPanel>

            <!-- Data -->
            <VExpansionPanel value="data">
              <VExpansionPanelTitle class="text-sm font-medium">Data</VExpansionPanelTitle>
              <VExpansionPanelText>
                <div class="space-y-4 px-1 pb-3 pt-1">
                  <!-- Topic mode toggle -->
                  <div>
                    <div class="text-[11px] text-gray-500 mb-1">Topic mode</div>
                    <VBtnToggle
                      :model-value="multiMode ? 'multi' : 'single'"
                      mandatory
                      density="compact"
                      variant="outlined"
                      divided
                      rounded="lg"
                      class="w-full"
                      @update:model-value="v => setMultiMode(v === 'multi')"
                    >
                      <VBtn value="single" class="flex-1">Single topic</VBtn>
                      <VBtn value="multi" class="flex-1">Multi-series</VBtn>
                    </VBtnToggle>
                  </div>

                  <!-- Single topic -->
                  <div v-if="!multiMode">
                    <div class="text-[11px] text-gray-500 mb-1">Topic</div>
                    <VTextField
                      :model-value="p.topic ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      class="border rounded-xl border-neutral-300 overflow-hidden font-mono"
                      placeholder="sensors/temperature"
                      @update:model-value="v => update('topic', v)"
                    />
                  </div>

                  <!-- Multi-series list -->
                  <div v-else class="space-y-2">
                    <div class="text-[11px] text-gray-500">Series</div>
                    <div
                      v-for="(s, i) in topics()"
                      :key="i"
                      class="flex items-center gap-1.5 bg-gray-50 rounded-xl p-2"
                    >
                      <input
                        type="color"
                        :value="s.color"
                        class="w-6 h-6 rounded cursor-pointer border border-gray-200 p-0 shrink-0"
                        @input="updateSeries(i, 'color', ($event.target as HTMLInputElement).value)"
                      />
                      <VTextField
                        :model-value="s.topic"
                        density="compact"
                        variant="solo-inverted"
                        flat
                        hide-details
                        class="border rounded-lg border-neutral-300 overflow-hidden font-mono flex-1"
                        placeholder="sensors/temp"
                        @update:model-value="v => updateSeries(i, 'topic', v ?? '')"
                      />
                      <VTextField
                        :model-value="s.label"
                        density="compact"
                        variant="solo-inverted"
                        flat
                        hide-details
                        class="border rounded-lg border-neutral-300 overflow-hidden w-20"
                        placeholder="Label"
                        @update:model-value="v => updateSeries(i, 'label', v ?? '')"
                      />
                      <VBtn
                        icon
                        variant="plain"
                        size="x-small"
                        color="error"
                        @click="removeSeries(i)"
                      >
                        <AppIcon icon="close" class="text-[13px]" />
                      </VBtn>
                    </div>
                    <VBtn
                      variant="tonal"
                      size="small"
                      color="primary"
                      class="w-full"
                      @click="addSeries"
                    >
                      <AppIcon icon="add" class="text-[14px] mr-1" /> Add series
                    </VBtn>
                  </div>

                  <!-- Window -->
                  <div class="grid grid-cols-2 gap-3">
                    <div>
                      <div class="text-[11px] text-gray-500 mb-1">Window (seconds)</div>
                      <VTextField
                        :model-value="p.windowSeconds ?? 60"
                        type="number"
                        min="5"
                        max="3600"
                        density="compact"
                        variant="solo-inverted"
                        flat
                        hide-details
                        class="border rounded-xl border-neutral-300 overflow-hidden"
                        @update:model-value="v => update('windowSeconds', Number(v))"
                      />
                    </div>
                    <div>
                      <div class="text-[11px] text-gray-500 mb-1">Y-axis label</div>
                      <VTextField
                        :model-value="p.yLabel ?? ''"
                        density="compact"
                        variant="solo-inverted"
                        flat
                        hide-details
                        class="border rounded-xl border-neutral-300 overflow-hidden"
                        placeholder="Value"
                        @update:model-value="v => update('yLabel', v)"
                      />
                    </div>
                  </div>

                  <div>
                    <div class="text-[11px] text-gray-500 mb-1">Tooltip value suffix</div>
                    <VTextField
                      :model-value="p.tooltipSuffix ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      class="border rounded-xl border-neutral-300 overflow-hidden"
                      placeholder="°C, kPa, …"
                      @update:model-value="v => update('tooltipSuffix', v)"
                    />
                  </div>

                  <div>
                    <div class="text-[11px] text-gray-500 mb-1">
                      JSON value key <span class="text-gray-400">(optional)</span>
                    </div>
                    <VTextField
                      :model-value="p.valueKey ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      class="border rounded-xl border-neutral-300 overflow-hidden font-mono"
                      placeholder="temperature"
                      @update:model-value="v => update('valueKey', v || undefined)"
                    />
                    <p class="text-[10px] text-gray-400 mt-1">
                      If the broker sends JSON, enter the key to extract e.g.
                      <code>temperature</code>
                    </p>
                  </div>

                  <div>
                    <div class="text-[11px] text-gray-500 mb-1">Max buffer points</div>
                    <VTextField
                      :model-value="p.maxPoints ?? 1000"
                      type="number"
                      min="100"
                      max="2000"
                      step="100"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      class="border rounded-xl border-neutral-300 overflow-hidden"
                      @update:model-value="v => update('maxPoints', Number(v))"
                    />
                    <p class="text-[10px] text-gray-400 mt-1">
                      Limits memory use on high-frequency topics (100–2,000)
                    </p>
                  </div>
                </div>
              </VExpansionPanelText>
            </VExpansionPanel>

            <!-- Display -->
            <VExpansionPanel value="display">
              <VExpansionPanelTitle class="text-sm font-medium">Display</VExpansionPanelTitle>
              <VExpansionPanelText>
                <div class="space-y-4 px-1 pb-3 pt-1">
                  <div>
                    <div class="text-[11px] text-gray-500 mb-1">Chart type</div>
                    <VBtnToggle
                      :model-value="p.chartType ?? 'line'"
                      mandatory
                      density="compact"
                      variant="outlined"
                      divided
                      rounded="lg"
                      class="w-full"
                      @update:model-value="v => update('chartType', v)"
                    >
                      <VBtn
                        v-for="ct in CHART_TYPES"
                        :key="ct.value"
                        :value="ct.value"
                        class="flex-1"
                      >
                        <AppIcon :icon="ct.icon" class="text-[14px] mr-1" />
                        {{ ct.label }}
                      </VBtn>
                    </VBtnToggle>
                  </div>

                  <div>
                    <div class="text-[11px] text-gray-500 mb-1">
                      Chart title <span class="text-gray-400">(optional)</span>
                    </div>
                    <VTextField
                      :model-value="p.title ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      class="border rounded-xl border-neutral-300 overflow-hidden"
                      placeholder="Sensor readings"
                      @update:model-value="v => update('title', v)"
                    />
                  </div>

                  <!-- Series color — only shown in single-topic mode -->
                  <div v-if="!multiMode">
                    <div class="text-[11px] text-gray-500 mb-1">Series color</div>
                    <div class="flex items-center gap-2">
                      <input
                        type="color"
                        :value="p.seriesColor ?? '#1a73e8'"
                        class="w-8 h-8 rounded-lg cursor-pointer border border-gray-200 p-0.5"
                        @input="update('seriesColor', ($event.target as HTMLInputElement).value)"
                      />
                      <VTextField
                        :model-value="p.seriesColor ?? '#1a73e8'"
                        density="compact"
                        variant="solo-inverted"
                        flat
                        hide-details
                        class="border rounded-xl border-neutral-300 overflow-hidden font-mono flex-1"
                        placeholder="#1a73e8"
                        @update:model-value="v => update('seriesColor', v)"
                      />
                    </div>
                  </div>
                </div>
              </VExpansionPanelText>
            </VExpansionPanel>

            <!-- Thresholds -->
            <VExpansionPanel value="thresholds">
              <VExpansionPanelTitle class="text-sm font-medium">Thresholds</VExpansionPanelTitle>
              <VExpansionPanelText>
                <div class="space-y-3 px-1 pb-3 pt-1">
                  <div class="space-y-1.5">
                    <div
                      v-for="(t, i) in thresholds()"
                      :key="i"
                      class="flex items-center gap-1.5 bg-gray-50 rounded-lg px-2 py-1.5"
                    >
                      <span
                        class="w-3 h-3 rounded-full shrink-0"
                        :style="{ background: t.color }"
                      />
                      <span class="text-xs font-mono text-gray-700">{{ t.value }}</span>
                      <span class="text-xs text-gray-400 truncate flex-1">{{ t.label }}</span>
                      <button class="text-red-400 hover:text-red-600" @click="removeThreshold(i)">
                        <AppIcon icon="close" class="text-[13px]" />
                      </button>
                    </div>
                  </div>

                  <div class="grid grid-cols-3 gap-1 items-end">
                    <div>
                      <div class="text-[10px] text-gray-500 mb-0.5">Value</div>
                      <VTextField
                        v-model="newThreshold.value"
                        type="number"
                        density="compact"
                        variant="solo-inverted"
                        flat
                        hide-details
                        class="border rounded-lg border-neutral-300 overflow-hidden"
                        placeholder="50"
                      />
                    </div>
                    <div>
                      <div class="text-[10px] text-gray-500 mb-0.5">Label</div>
                      <VTextField
                        v-model="newThreshold.label"
                        density="compact"
                        variant="solo-inverted"
                        flat
                        hide-details
                        class="border rounded-lg border-neutral-300 overflow-hidden"
                        placeholder="High"
                      />
                    </div>
                    <div class="flex gap-1 items-center">
                      <div class="flex-1">
                        <div class="text-[10px] text-gray-500 mb-0.5">Color</div>
                        <input
                          v-model="newThreshold.color"
                          type="color"
                          class="w-full h-7.5 rounded-lg border border-gray-200 p-0.5 cursor-pointer"
                        />
                      </div>
                      <VBtn
                        class="mb-0.5"
                        color="primary"
                        size="small"
                        variant="tonal"
                        icon
                        @click="addThreshold"
                      >
                        <AppIcon icon="add" class="text-[14px]" />
                      </VBtn>
                    </div>
                  </div>

                  <p v-if="!thresholds().length" class="text-[11px] text-gray-400 text-center py-1">
                    No thresholds yet — add one above.
                  </p>
                </div>
              </VExpansionPanelText>
            </VExpansionPanel>
          </VExpansionPanels>
        </VSheet>
      </VTabsWindowItem>

      <!-- ══ CONTAINER TAB ══════════════════════════════════════════════════════ -->
      <VTabsWindowItem value="container">
        <PanelContainerStyle :block="block" />
      </VTabsWindowItem>
    </VTabsWindow>
  </VSheet>
</template>
