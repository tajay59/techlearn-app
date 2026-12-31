<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import PanelContainerStyle from './PanelContainerStyle.vue'
import SwitchRow from './parts/SwitchRow.vue'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as Record<string, any>)
function update(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

const tab = ref('component')
const openSections = ref(['connection', 'display', 'thresholds'])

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
</script>

<template>
  <VSheet>
    <VTabs v-model="tab" color="primary">
      <VTab value="component">Component</VTab>
      <VTab value="container">Container</VTab>
    </VTabs>
    <VDivider />

    <VTabsWindow v-model="tab">
      <!-- ══════════════════════════════════════════════
            COMPONENT TAB
      ══════════════════════════════════════════════ -->
      <VTabsWindowItem value="component">
        <VSheet>
          <VExpansionPanels v-model="openSections" multiple>
            <!-- Connection -->
            <VExpansionPanel value="connection">
              <VExpansionPanelTitle>Connection</VExpansionPanelTitle>
              <VExpansionPanelText>
                <div class="space-y-3">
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
                      If broker sends JSON, enter the key to extract e.g. "temperature"
                    </p>
                  </div>
                </div>
              </VExpansionPanelText>
            </VExpansionPanel>

            <!-- Display -->
            <VExpansionPanel value="display">
              <VExpansionPanelTitle>Display</VExpansionPanelTitle>
              <VExpansionPanelText>
                <div class="space-y-3">
                  <div>
                    <div class="insp-label">Label</div>
                    <VTextField
                      aria-label="Label"
                      :model-value="p.label ?? ''"
                      density="compact"
                      hide-details
                      placeholder="Temperature"
                      @update:model-value="v => update('label', v)"
                    />
                  </div>

                  <div class="grid grid-cols-2 gap-3">
                    <div>
                      <div class="insp-label">Unit</div>
                      <VTextField
                        aria-label="Unit"
                        :model-value="p.unit ?? ''"
                        density="compact"
                        hide-details
                        placeholder="°C"
                        @update:model-value="v => update('unit', v)"
                      />
                    </div>
                    <div>
                      <div class="insp-label">Decimal places</div>
                      <VTextField
                        aria-label="Decimal places"
                        :model-value="
                          String(p.decimalPlaces ?? p.decimals ?? p.decimal_places ?? 1)
                        "
                        density="compact"
                        hide-details
                        type="number"
                        min="0"
                        max="10"
                        @update:model-value="v => update('decimalPlaces', Number(v))"
                      />
                    </div>
                  </div>

                  <div>
                    <div class="insp-label">Time window (seconds)</div>
                    <VTextField
                      aria-label="Time window (seconds)"
                      :model-value="String(p.windowSeconds ?? 60)"
                      density="compact"
                      hide-details
                      type="number"
                      min="10"
                      max="3600"
                      step="10"
                      @update:model-value="v => update('windowSeconds', Number(v))"
                    />
                    <p class="insp-hint">Rolling window for sparkline and min/max/avg stats</p>
                  </div>

                  <div class="space-y-2 pt-1">
                    <SwitchRow
                      label="Show sparkline"
                      :on="p.showSparkline !== false"
                      @change="v => update('showSparkline', v)"
                    />
                    <SwitchRow
                      label="Show min / max / avg"
                      :on="p.showStats !== false"
                      @change="v => update('showStats', v)"
                    />
                  </div>
                </div>
              </VExpansionPanelText>
            </VExpansionPanel>

            <!-- Thresholds -->
            <VExpansionPanel value="thresholds">
              <VExpansionPanelTitle>Thresholds</VExpansionPanelTitle>
              <VExpansionPanelText>
                <div class="space-y-3">
                  <p class="insp-label">
                    Thresholds colour the accent bar and value when the reading meets or exceeds the
                    set value. Higher thresholds take priority.
                  </p>

                  <!-- Existing thresholds -->
                  <div class="space-y-1.5">
                    <div
                      v-for="(t, i) in thresholds()"
                      :key="i"
                      class="flex items-center gap-2 bg-b-surface rounded-brand px-2 py-1.5"
                    >
                      <span
                        class="w-3 h-3 rounded-full shrink-0"
                        :style="{ background: t.color }"
                      />
                      <span class="text-xs font-mono text-b-ink2 w-12 shrink-0"
                        >≥ {{ t.value }}</span
                      >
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
                    <p
                      v-if="!thresholds().length"
                      class="text-[12px] text-b-muted text-center py-2"
                    >
                      No thresholds set
                    </p>
                  </div>

                  <!-- Add new threshold -->
                  <div class="border border-dashed border-b-border rounded-brand p-3 space-y-2">
                    <div class="insp-group">Add threshold</div>
                    <div class="grid grid-cols-2 gap-2">
                      <div>
                        <div class="insp-label">Value (≥)</div>
                        <VTextField
                          aria-label="Value (≥)"
                          v-model="newThreshold.value"
                          density="compact"
                          hide-details
                          type="number"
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
                    </div>
                    <div class="flex items-end gap-2">
                      <div class="flex-1">
                        <div class="insp-label">Color</div>
                        <input
                          aria-label="Color"
                          v-model="newThreshold.color"
                          type="color"
                          class="w-full h-8 rounded-brand border border-b-border2 p-0.5 cursor-pointer"
                        />
                      </div>
                      <button type="button" class="btn btn-sm shrink-0" @click="addThreshold">
                        Add
                      </button>
                    </div>
                  </div>
                </div>
              </VExpansionPanelText>
            </VExpansionPanel>
          </VExpansionPanels>
        </VSheet>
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
