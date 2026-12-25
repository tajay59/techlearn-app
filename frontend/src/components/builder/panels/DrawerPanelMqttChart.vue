<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import PanelContainerStyle from './PanelContainerStyle.vue'
import ChoiceBar from './parts/ChoiceBar.vue'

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

const TOPIC_MODE_OPTIONS = [
  { value: 'single', label: 'Single topic' },
  { value: 'multi', label: 'Multi-series' },
] as const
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
                <div class="space-y-4">
                  <div>
                    <div class="insp-label">Broker ID</div>
                    <VTextField
                      aria-label="Broker ID"
                      :model-value="p.brokerId ?? ''"
                      density="compact"
                      hide-details
                      class="font-mono"
                      placeholder="broker-uuid"
                      @update:model-value="v => update('brokerId', v)"
                    />
                  </div>

                  <div>
                    <div class="insp-label">QoS</div>
                    <VSelect
                      aria-label="QoS"
                      :model-value="p.qos ?? 0"
                      :items="QOS_OPTIONS"
                      item-title="label"
                      item-value="value"
                      density="compact"
                      hide-details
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
                <div class="space-y-4">
                  <!-- Topic mode toggle -->
                  <div>
                    <div class="insp-label">Topic mode</div>
                    <ChoiceBar
                      label="Topic mode"
                      :model-value="multiMode ? 'multi' : 'single'"
                      :options="TOPIC_MODE_OPTIONS"
                      @update:model-value="v => setMultiMode(v === 'multi')"
                    />
                  </div>

                  <!-- Single topic -->
                  <div v-if="!multiMode">
                    <div class="insp-label">Topic</div>
                    <VTextField
                      aria-label="Topic"
                      :model-value="p.topic ?? ''"
                      density="compact"
                      hide-details
                      class="font-mono"
                      placeholder="sensors/temperature"
                      @update:model-value="v => update('topic', v)"
                    />
                  </div>

                  <!-- Multi-series list -->
                  <div v-else class="space-y-2">
                    <div class="insp-label">Series</div>
                    <div
                      v-for="(s, i) in topics()"
                      :key="i"
                      class="flex items-center gap-1.5 bg-b-surface rounded-brand p-2"
                    >
                      <input
                        aria-label="Series"
                        type="color"
                        :value="s.color"
                        class="w-6 h-6 rounded-chip cursor-pointer border border-b-border p-0 shrink-0"
                        @input="updateSeries(i, 'color', ($event.target as HTMLInputElement).value)"
                      />
                      <VTextField
                        aria-label="Series"
                        :model-value="s.topic"
                        density="compact"
                        hide-details
                        class="font-mono flex-1"
                        placeholder="sensors/temp"
                        @update:model-value="v => updateSeries(i, 'topic', v ?? '')"
                      />
                      <VTextField
                        :model-value="s.label"
                        density="compact"
                        hide-details
                        class="w-20"
                        placeholder="Label"
                        @update:model-value="v => updateSeries(i, 'label', v ?? '')"
                      />
                      <button
                        type="button"
                        class="insp-icon insp-remove"
                        title="Remove series"
                        aria-label="Remove series"
                        @click="removeSeries(i)"
                      >
                        <AppIcon icon="close" size="16" />
                      </button>
                    </div>
                    <button type="button" class="btn btn-sm w-full" @click="addSeries">
                      <AppIcon icon="add" size="16" />Add series
                    </button>
                  </div>

                  <!-- Window -->
                  <div class="grid grid-cols-2 gap-3">
                    <div>
                      <div class="insp-label">Window (seconds)</div>
                      <VTextField
                        aria-label="Window (seconds)"
                        :model-value="p.windowSeconds ?? 60"
                        type="number"
                        min="5"
                        max="3600"
                        density="compact"
                        hide-details
                        @update:model-value="v => update('windowSeconds', Number(v))"
                      />
                    </div>
                    <div>
                      <div class="insp-label">Y-axis label</div>
                      <VTextField
                        aria-label="Y-axis label"
                        :model-value="p.yLabel ?? ''"
                        density="compact"
                        hide-details
                        placeholder="Value"
                        @update:model-value="v => update('yLabel', v)"
                      />
                    </div>
                  </div>

                  <div>
                    <div class="insp-label">Tooltip value suffix</div>
                    <VTextField
                      aria-label="Tooltip value suffix"
                      :model-value="p.tooltipSuffix ?? ''"
                      density="compact"
                      hide-details
                      placeholder="°C, kPa, …"
                      @update:model-value="v => update('tooltipSuffix', v)"
                    />
                  </div>

                  <div>
                    <div class="insp-label">
                      JSON value key <span class="text-b-muted">(optional)</span>
                    </div>
                    <VTextField
                      aria-label="JSON value key"
                      :model-value="p.valueKey ?? ''"
                      density="compact"
                      hide-details
                      class="font-mono"
                      placeholder="temperature"
                      @update:model-value="v => update('valueKey', v || undefined)"
                    />
                    <p class="insp-hint">
                      If the broker sends JSON, enter the key to extract e.g.
                      <code>temperature</code>
                    </p>
                  </div>

                  <div>
                    <div class="insp-label">Max buffer points</div>
                    <VTextField
                      aria-label="Max buffer points"
                      :model-value="p.maxPoints ?? 1000"
                      type="number"
                      min="100"
                      max="2000"
                      step="100"
                      density="compact"
                      hide-details
                      @update:model-value="v => update('maxPoints', Number(v))"
                    />
                    <p class="insp-hint">Limits memory use on high-frequency topics (100–2,000)</p>
                  </div>
                </div>
              </VExpansionPanelText>
            </VExpansionPanel>

            <!-- Display -->
            <VExpansionPanel value="display">
              <VExpansionPanelTitle class="text-sm font-medium">Display</VExpansionPanelTitle>
              <VExpansionPanelText>
                <div class="space-y-4">
                  <div>
                    <div class="insp-label">Chart type</div>
                    <ChoiceBar
                      label="Chart type"
                      :model-value="p.chartType ?? 'line'"
                      :options="CHART_TYPES"
                      @update:model-value="v => update('chartType', v)"
                    />
                  </div>

                  <div>
                    <div class="insp-label">
                      Chart title <span class="text-b-muted">(optional)</span>
                    </div>
                    <VTextField
                      aria-label="Chart title"
                      :model-value="p.title ?? ''"
                      density="compact"
                      hide-details
                      placeholder="Sensor readings"
                      @update:model-value="v => update('title', v)"
                    />
                  </div>

                  <!-- Series color — only shown in single-topic mode -->
                  <div v-if="!multiMode">
                    <div class="insp-label">Series color</div>
                    <div class="flex items-center gap-2">
                      <input
                        aria-label="Series color"
                        type="color"
                        :value="p.seriesColor ?? '#1a73e8'"
                        class="w-8 h-8 rounded-brand cursor-pointer border border-b-border p-0.5"
                        @input="update('seriesColor', ($event.target as HTMLInputElement).value)"
                      />
                      <VTextField
                        aria-label="Series color"
                        :model-value="p.seriesColor ?? '#1a73e8'"
                        density="compact"
                        hide-details
                        class="font-mono flex-1"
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
                <div class="space-y-3">
                  <div class="space-y-1.5">
                    <div
                      v-for="(t, i) in thresholds()"
                      :key="i"
                      class="flex items-center gap-1.5 bg-b-surface rounded-brand px-2 py-1.5"
                    >
                      <span
                        class="w-3 h-3 rounded-full shrink-0"
                        :style="{ background: t.color }"
                      />
                      <span class="text-xs font-mono text-b-ink2">{{ t.value }}</span>
                      <span class="text-xs text-b-muted truncate flex-1">{{ t.label }}</span>
                      <button
                        type="button"
                        class="insp-icon insp-remove"
                        title="Remove threshold"
                        aria-label="Remove threshold"
                        @click="removeThreshold(i)"
                      >
                        <AppIcon icon="close" size="16" />
                      </button>
                    </div>
                  </div>

                  <div class="grid grid-cols-3 gap-1 items-end">
                    <div>
                      <div class="insp-label">Value</div>
                      <VTextField
                        aria-label="Value"
                        v-model="newThreshold.value"
                        type="number"
                        density="compact"
                        hide-details
                        placeholder="50"
                      />
                    </div>
                    <div>
                      <div class="insp-label">Label</div>
                      <VTextField
                        aria-label="Label"
                        v-model="newThreshold.label"
                        density="compact"
                        hide-details
                        placeholder="High"
                      />
                    </div>
                    <div class="flex gap-1 items-center">
                      <div class="flex-1">
                        <div class="insp-label">Color</div>
                        <input
                          aria-label="Color"
                          v-model="newThreshold.color"
                          type="color"
                          class="w-full h-7.5 rounded-brand border border-b-border p-0.5 cursor-pointer"
                        />
                      </div>
                      <button
                        type="button"
                        class="insp-icon"
                        title="Add threshold"
                        aria-label="Add threshold"
                        @click="addThreshold"
                      >
                        <AppIcon icon="add" size="16" />
                      </button>
                    </div>
                  </div>

                  <p v-if="!thresholds().length" class="text-[12px] text-b-muted text-center py-1">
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
