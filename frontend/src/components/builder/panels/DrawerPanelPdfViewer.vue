<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import AssetPickerDialog from '@/components/shared/AssetPickerDialog.vue'
import PanelContainerStyle from './PanelContainerStyle.vue'
import AddressWarning from './AddressWarning.vue'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as Record<string, any>)

function update(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

const tab = ref('component')

// ── Asset picker ───────────────────────────────────────────────────────────────

const assetPickerOpen = ref(false)

function onAssetSelect(id: string) {
  update('asset_id', id)
  update('src', '')
}
</script>

<template>
  <VSheet class="flex flex-col h-full" color="transparent">
    <!-- Tabs -->
    <VTabs v-model="tab" density="compact" class="shrink-0 border-b border-gray-100">
      <VTab value="component">Component</VTab>
      <VTab value="container">Container</VTab>
    </VTabs>

    <VTabsWindow v-model="tab" class="flex-1 overflow-y-auto">
      <!-- ══════════════════════════════════════════════
            COMPONENT TAB
      ══════════════════════════════════════════════ -->
      <VTabsWindowItem value="component">
        <VExpansionPanels multiple :model-value="[0, 1, 2, 3]">
          <!-- PDF Source -->
          <VExpansionPanel :value="0">
            <VExpansionPanelTitle>PDF Source</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3 pb-2">
                <!-- Asset picker -->
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Library asset</div>
                  <div class="flex gap-2 items-center">
                    <div
                      class="flex-1 text-xs text-gray-600 truncate bg-gray-50 border border-gray-200 rounded-xl px-3 py-2 min-h-8.5"
                    >
                      {{ p.asset_id || 'No file selected' }}
                    </div>
                    <VBtn
                      variant="outlined"
                      size="small"
                      color="primary"
                      prepend-icon="picture_as_pdf_outline"
                      @click="assetPickerOpen = true"
                      >Browse</VBtn
                    >
                    <VBtn
                      v-if="p.asset_id"
                      variant="text"
                      size="small"
                      icon="close"
                      color="error"
                      @click="update('asset_id', '')"
                    />
                  </div>
                  <AssetPickerDialog
                    v-model="assetPickerOpen"
                    :types="['pdf']"
                    :current-value="p.asset_id || undefined"
                    :tutorial-id="builder.tutorialId ?? undefined"
                    :block-id="block.id"
                    @select="onAssetSelect"
                  />
                </div>

                <div class="flex items-center gap-2 text-[11px] text-gray-400">
                  <div class="flex-1 h-px bg-gray-200" />
                  <span>or URL</span>
                  <div class="flex-1 h-px bg-gray-200" />
                </div>

                <!-- URL field -->
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Direct URL</div>
                  <VTextField
                    :model-value="(p.src as string) ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    placeholder="https://…"
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="
                      v => {
                        update('src', v)
                        update('asset_id', '')
                      }
                    "
                  />
                  <AddressWarning :value="p.src" kind="file" />
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- Display -->
          <VExpansionPanel :value="1">
            <VExpansionPanelTitle>Display</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-4 pb-2">
                <!-- Initial page -->
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Initial page</div>
                  <VTextField
                    :model-value="(p.initial_page as number) ?? 1"
                    type="number"
                    min="1"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('initial_page', Number(v))"
                  />
                </div>

                <!-- Height / fill container -->
                <div>
                  <div class="flex items-center justify-between mb-1">
                    <div class="text-[11px] text-gray-500">Height</div>
                    <div class="flex items-center gap-1.5">
                      <span class="text-[11px] text-gray-500">Fill container</span>
                      <VSwitch
                        :model-value="!!p.fill_container"
                        density="compact"
                        hide-details
                        color="primary"
                        class="shrink-0"
                        @update:model-value="v => update('fill_container', v)"
                        inset
                      />
                    </div>
                  </div>
                  <VTextField
                    :model-value="(p.height as string) ?? '600px'"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    placeholder="600px"
                    :disabled="!!p.fill_container"
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('height', v)"
                  />
                </div>

                <!-- Zoom -->
                <div>
                  <div class="flex items-center justify-between mb-2">
                    <div class="text-[11px] text-gray-500">Initial zoom</div>
                    <span class="text-[11px] font-medium text-gray-700">{{ p.zoom ?? 100 }}%</span>
                  </div>
                  <VSlider
                    :model-value="(p.zoom as number) ?? 100"
                    :min="25"
                    :max="200"
                    :step="25"
                    color="primary"
                    hide-details
                    density="compact"
                    thumb-label
                    @update:model-value="v => update('zoom', v)"
                  />
                  <div class="flex justify-between text-[10px] text-gray-400 mt-0.5 px-1">
                    <span>25%</span>
                    <span>200%</span>
                  </div>
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- Viewer Controls -->
          <VExpansionPanel :value="2">
            <VExpansionPanelTitle>Viewer Controls</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-1 pb-2">
                <div class="flex items-center justify-between py-1">
                  <span class="text-[13px] text-gray-700">Show toolbar</span>
                  <VSwitch
                    :model-value="(p.show_toolbar as boolean) !== false"
                    density="compact"
                    hide-details
                    color="primary"
                    @update:model-value="v => update('show_toolbar', v)"
                    inset
                  />
                </div>
                <div class="text-[11px] text-gray-400 -mt-1 pb-1">
                  Page navigation, zoom and download controls
                </div>

                <VDivider />

                <div class="flex items-center justify-between py-1">
                  <span class="text-[13px] text-gray-700">Allow download</span>
                  <VSwitch
                    :model-value="(p.allow_download as boolean) !== false"
                    density="compact"
                    hide-details
                    color="primary"
                    @update:model-value="v => update('allow_download', v)"
                    inset
                  />
                </div>
                <div class="text-[11px] text-gray-400 -mt-1">
                  Shows a download button in the toolbar
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- Caption -->
          <VExpansionPanel :value="3">
            <VExpansionPanelTitle>Caption</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="pb-2">
                <VTextField
                  :model-value="(p.caption as string) ?? ''"
                  density="compact"
                  variant="solo-inverted"
                  flat
                  hide-details
                  placeholder="Optional caption displayed below the PDF…"
                  class="border rounded-xl border-neutral-300 overflow-hidden"
                  @update:model-value="v => update('caption', v)"
                />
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
