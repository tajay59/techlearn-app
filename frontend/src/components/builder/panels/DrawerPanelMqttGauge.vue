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
const openSections = ref(['connection', 'display', 'zones'])

const newZone = ref({ from: '', to: '', color: '#55BF3B' })

function zones(): { from: number; to: number; color: string }[] {
  return Array.isArray(p.value.colorZones) ? p.value.colorZones : []
}

function addZone() {
  const from = Number(newZone.value.from)
  const to = Number(newZone.value.to)
  if (isNaN(from) || isNaN(to) || from >= to) return
  update('colorZones', [...zones(), { from, to, color: newZone.value.color }])
  newZone.value = { from: '', to: '', color: '#55BF3B' }
}

function removeZone(i: number) {
  update(
    'colorZones',
    zones().filter((_, idx) => idx !== i),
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
                      placeholder="sensors/speed"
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
                      placeholder="speed"
                      @update:model-value="v => update('valueKey', v || undefined)"
                    />
                    <p class="text-[10px] text-gray-400 mt-1">
                      If broker sends JSON, enter the key to extract e.g. "speed"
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
                      placeholder="Speed"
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
                        placeholder="km/h"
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

                  <div class="grid grid-cols-2 gap-3">
                    <div>
                      <div class="text-[11px] text-gray-500 mb-1">Min value</div>
                      <VTextField
                        :model-value="String(p.min ?? 0)"
                        density="compact"
                        variant="solo-inverted"
                        flat
                        hide-details
                        class="border rounded-xl border-neutral-300 overflow-hidden"
                        type="number"
                        @update:model-value="v => update('min', Number(v))"
                      />
                    </div>
                    <div>
                      <div class="text-[11px] text-gray-500 mb-1">Max value</div>
                      <VTextField
                        :model-value="String(p.max ?? 100)"
                        density="compact"
                        variant="solo-inverted"
                        flat
                        hide-details
                        class="border rounded-xl border-neutral-300 overflow-hidden"
                        type="number"
                        @update:model-value="v => update('max', Number(v))"
                      />
                    </div>
                  </div>
                </div>
              </VExpansionPanelText>
            </VExpansionPanel>

            <!-- Color Zones -->
            <VExpansionPanel value="zones">
              <VExpansionPanelTitle>Color Zones</VExpansionPanelTitle>
              <VExpansionPanelText>
                <div class="space-y-3 px-4 pb-4 pt-1">
                  <p class="text-[10px] text-gray-400">
                    Zones colour the gauge arc bands. If none are set, a default green / yellow /
                    red split is used.
                  </p>

                  <!-- Existing zones -->
                  <div class="space-y-1.5">
                    <div
                      v-for="(z, i) in zones()"
                      :key="i"
                      class="flex items-center gap-2 bg-gray-50 rounded-lg px-2 py-1.5"
                    >
                      <span
                        class="w-3 h-3 rounded-full shrink-0"
                        :style="{ background: z.color }"
                      />
                      <span class="text-xs font-mono text-gray-700 flex-1"
                        >{{ z.from }} → {{ z.to }}</span
                      >
                      <button
                        class="text-red-400 hover:text-red-600 shrink-0"
                        @click="removeZone(i)"
                      >
                        <AppIcon icon="close" class="text-[13px]" />
                      </button>
                    </div>
                    <p v-if="!zones().length" class="text-[11px] text-gray-400 text-center py-2">
                      No zones — default split active
                    </p>
                  </div>

                  <!-- Add new zone -->
                  <div class="border border-dashed border-gray-200 rounded-xl p-3 space-y-2">
                    <div class="text-[10px] font-semibold text-gray-400 uppercase tracking-wide">
                      Add zone
                    </div>
                    <div class="grid grid-cols-2 gap-2">
                      <div>
                        <div class="text-[11px] text-gray-500 mb-1">From</div>
                        <VTextField
                          v-model="newZone.from"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          class="border rounded-xl border-neutral-300 overflow-hidden"
                          type="number"
                          placeholder="0"
                        />
                      </div>
                      <div>
                        <div class="text-[11px] text-gray-500 mb-1">To</div>
                        <VTextField
                          v-model="newZone.to"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          class="border rounded-xl border-neutral-300 overflow-hidden"
                          type="number"
                          placeholder="60"
                        />
                      </div>
                    </div>
                    <div class="flex items-end gap-2">
                      <div class="flex-1">
                        <div class="text-[11px] text-gray-500 mb-1">Color</div>
                        <input
                          v-model="newZone.color"
                          type="color"
                          class="w-full h-8 rounded-lg border border-neutral-300 p-0.5 cursor-pointer"
                        />
                      </div>
                      <VBtn
                        color="primary"
                        size="small"
                        variant="tonal"
                        class="mb-0.5"
                        @click="addZone"
                        >Add</VBtn
                      >
                    </div>
                    <p class="text-[10px] text-gray-400">
                      Zones must not overlap. "From" must be less than "To".
                    </p>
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
