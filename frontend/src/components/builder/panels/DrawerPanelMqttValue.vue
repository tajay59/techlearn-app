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
                <div class="space-y-3 px-4 pb-4 pt-1">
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
                <div class="space-y-3 px-4 pb-4 pt-1">
                  <div>
                    <div class="text-[11px] text-gray-500 mb-1">Label</div>
                    <VTextField
                      :model-value="p.label ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      class="border rounded-xl border-neutral-300 overflow-hidden"
                      placeholder="Temperature"
                      @update:model-value="v => update('label', v)"
                    />
                  </div>

                  <div class="grid grid-cols-2 gap-3">
                    <div>
                      <div class="text-[11px] text-gray-500 mb-1">Unit</div>
                      <VTextField
                        :model-value="p.unit ?? ''"
                        density="compact"
                        variant="solo-inverted"
                        flat
                        hide-details
                        class="border rounded-xl border-neutral-300 overflow-hidden"
                        placeholder="°C"
                        @update:model-value="v => update('unit', v)"
                      />
                    </div>
                    <div>
                      <div class="text-[11px] text-gray-500 mb-1">Decimal places</div>
                      <VTextField
                        :model-value="
                          String(p.decimalPlaces ?? p.decimals ?? p.decimal_places ?? 1)
                        "
                        density="compact"
                        variant="solo-inverted"
                        flat
                        hide-details
                        class="border rounded-xl border-neutral-300 overflow-hidden"
                        type="number"
                        min="0"
                        max="10"
                        @update:model-value="v => update('decimalPlaces', Number(v))"
                      />
                    </div>
                  </div>

                  <div>
                    <div class="text-[11px] text-gray-500 mb-1">Time window (seconds)</div>
                    <VTextField
                      :model-value="String(p.windowSeconds ?? 60)"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      class="border rounded-xl border-neutral-300 overflow-hidden"
                      type="number"
                      min="10"
                      max="3600"
                      step="10"
                      @update:model-value="v => update('windowSeconds', Number(v))"
                    />
                    <p class="text-[10px] text-gray-400 mt-1">
                      Rolling window for sparkline and min/max/avg stats
                    </p>
                  </div>

                  <div class="space-y-2 pt-1">
                    <div class="flex items-center justify-between">
                      <div class="text-[11px] text-gray-500">Show sparkline</div>
                      <VSwitch
                        :model-value="p.showSparkline !== false"
                        density="compact"
                        color="primary"
                        inset
                        hide-details
                        @update:model-value="v => update('showSparkline', v)"
                      />
                    </div>
                    <div class="flex items-center justify-between">
                      <div class="text-[11px] text-gray-500">Show min / max / avg</div>
                      <VSwitch
                        :model-value="p.showStats !== false"
                        density="compact"
                        color="primary"
                        inset
                        hide-details
                        @update:model-value="v => update('showStats', v)"
                      />
                    </div>
                  </div>
                </div>
              </VExpansionPanelText>
            </VExpansionPanel>

            <!-- Thresholds -->
            <VExpansionPanel value="thresholds">
              <VExpansionPanelTitle>Thresholds</VExpansionPanelTitle>
              <VExpansionPanelText>
                <div class="space-y-3 px-4 pb-4 pt-1">
                  <p class="text-[10px] text-gray-400">
                    Thresholds colour the accent bar and value when the reading meets or exceeds the
                    set value. Higher thresholds take priority.
                  </p>

                  <!-- Existing thresholds -->
                  <div class="space-y-1.5">
                    <div
                      v-for="(t, i) in thresholds()"
                      :key="i"
                      class="flex items-center gap-2 bg-gray-50 rounded-lg px-2 py-1.5"
                    >
                      <span
                        class="w-3 h-3 rounded-full shrink-0"
                        :style="{ background: t.color }"
                      />
                      <span class="text-xs font-mono text-gray-700 w-12 shrink-0"
                        >≥ {{ t.value }}</span
                      >
                      <span class="text-xs text-gray-500 truncate flex-1">{{ t.label }}</span>
                      <button
                        class="text-red-400 hover:text-red-600 shrink-0"
                        @click="removeThreshold(i)"
                      >
                        <AppIcon icon="close" class="text-[13px]" />
                      </button>
                    </div>
                    <p
                      v-if="!thresholds().length"
                      class="text-[11px] text-gray-400 text-center py-2"
                    >
                      No thresholds set
                    </p>
                  </div>

                  <!-- Add new threshold -->
                  <div class="border border-dashed border-gray-200 rounded-xl p-3 space-y-2">
                    <div class="text-[10px] font-semibold text-gray-400 uppercase tracking-wide">
                      Add threshold
                    </div>
                    <div class="grid grid-cols-2 gap-2">
                      <div>
                        <div class="text-[11px] text-gray-500 mb-1">Value (≥)</div>
                        <VTextField
                          v-model="newThreshold.value"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          class="border rounded-xl border-neutral-300 overflow-hidden"
                          type="number"
                          placeholder="50"
                        />
                      </div>
                      <div>
                        <div class="text-[11px] text-gray-500 mb-1">Label</div>
                        <VTextField
                          v-model="newThreshold.label"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          class="border rounded-xl border-neutral-300 overflow-hidden"
                          placeholder="High"
                        />
                      </div>
                    </div>
                    <div class="flex items-end gap-2">
                      <div class="flex-1">
                        <div class="text-[11px] text-gray-500 mb-1">Color</div>
                        <input
                          v-model="newThreshold.color"
                          type="color"
                          class="w-full h-8 rounded-lg border border-neutral-300 p-0.5 cursor-pointer"
                        />
                      </div>
                      <VBtn
                        color="primary"
                        size="small"
                        variant="tonal"
                        class="mb-0.5"
                        @click="addThreshold"
                        >Add</VBtn
                      >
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
