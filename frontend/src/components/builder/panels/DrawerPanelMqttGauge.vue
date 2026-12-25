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
                      placeholder="sensors/speed"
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
                      placeholder="speed"
                      @update:model-value="v => update('valueKey', v || undefined)"
                    />
                    <p class="insp-hint">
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
                <div class="space-y-3">
                  <div>
                    <div class="insp-label">Label</div>
                    <VTextField
                      aria-label="Label"
                      :model-value="p.label ?? ''"
                      density="compact"
                      hide-details
                      placeholder="Speed"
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
                        placeholder="km/h"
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

                  <div class="grid grid-cols-2 gap-3">
                    <div>
                      <div class="insp-label">Min value</div>
                      <VTextField
                        aria-label="Min value"
                        :model-value="String(p.min ?? 0)"
                        density="compact"
                        hide-details
                        type="number"
                        @update:model-value="v => update('min', Number(v))"
                      />
                    </div>
                    <div>
                      <div class="insp-label">Max value</div>
                      <VTextField
                        aria-label="Max value"
                        :model-value="String(p.max ?? 100)"
                        density="compact"
                        hide-details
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
                <div class="space-y-3">
                  <p class="insp-label">
                    Zones colour the gauge arc bands. If none are set, a default green / yellow /
                    red split is used.
                  </p>

                  <!-- Existing zones -->
                  <div class="space-y-1.5">
                    <div
                      v-for="(z, i) in zones()"
                      :key="i"
                      class="flex items-center gap-2 bg-b-surface rounded-brand px-2 py-1.5"
                    >
                      <span
                        class="w-3 h-3 rounded-full shrink-0"
                        :style="{ background: z.color }"
                      />
                      <span class="text-xs font-mono text-b-ink2 flex-1"
                        >{{ z.from }} → {{ z.to }}</span
                      >
                      <button
                        type="button"
                        class="insp-icon insp-remove"
                        title="Remove zone"
                        aria-label="Remove zone"
                        @click="removeZone(i)"
                      >
                        <AppIcon icon="close" size="16" />
                      </button>
                    </div>
                    <p v-if="!zones().length" class="text-[12px] text-b-muted text-center py-2">
                      No zones — default split active
                    </p>
                  </div>

                  <!-- Add new zone -->
                  <div class="border border-dashed border-b-border rounded-brand p-3 space-y-2">
                    <div class="insp-group">Add zone</div>
                    <div class="grid grid-cols-2 gap-2">
                      <div>
                        <div class="insp-label">From</div>
                        <VTextField
                          aria-label="From"
                          v-model="newZone.from"
                          density="compact"
                          hide-details
                          type="number"
                          placeholder="0"
                        />
                      </div>
                      <div>
                        <div class="insp-label">To</div>
                        <VTextField
                          aria-label="To"
                          v-model="newZone.to"
                          density="compact"
                          hide-details
                          type="number"
                          placeholder="60"
                        />
                      </div>
                    </div>
                    <div class="flex items-end gap-2">
                      <div class="flex-1">
                        <div class="insp-label">Color</div>
                        <input
                          aria-label="Color"
                          v-model="newZone.color"
                          type="color"
                          class="w-full h-8 rounded-brand border border-b-border2 p-0.5 cursor-pointer"
                        />
                      </div>
                      <button type="button" class="btn btn-sm shrink-0" @click="addZone">
                        Add
                      </button>
                    </div>
                    <p class="insp-label">Zones must not overlap. "From" must be less than "To".</p>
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
