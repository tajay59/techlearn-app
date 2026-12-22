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
        <VExpansionPanels multiple :model-value="[0, 1]">
          <!-- File -->
          <VExpansionPanel :value="0">
            <VExpansionPanelTitle>File</VExpansionPanelTitle>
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
                      prepend-icon="mdi-folder-open-outline"
                      @click="assetPickerOpen = true"
                      >Browse</VBtn
                    >
                    <VBtn
                      v-if="p.asset_id"
                      variant="text"
                      size="small"
                      icon="mdi-close"
                      color="error"
                      @click="update('asset_id', '')"
                    />
                  </div>
                  <AssetPickerDialog
                    v-model="assetPickerOpen"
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

          <!-- Content -->
          <VExpansionPanel :value="1">
            <VExpansionPanelTitle>Content</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3 pb-2">
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Button label</div>
                  <VTextField
                    :model-value="(p.label as string) ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    placeholder="Download"
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('label', v)"
                  />
                </div>

                <div>
                  <div class="text-[11px] text-gray-500 mb-1">
                    Description <span class="text-gray-400">(optional)</span>
                  </div>
                  <VTextarea
                    :model-value="(p.description as string) ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    rows="2"
                    auto-grow
                    placeholder="A short description of the file…"
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('description', v)"
                  />
                </div>

                <div>
                  <div class="text-[11px] text-gray-500 mb-1">
                    File size hint <span class="text-gray-400">(optional)</span>
                  </div>
                  <VTextField
                    :model-value="(p.sizeHint as string) ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    placeholder="e.g. 2.4 MB"
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('sizeHint', v)"
                  />
                </div>

                <div>
                  <div class="text-[11px] text-gray-500 mb-1">
                    Filename override <span class="text-gray-400">(optional)</span>
                  </div>
                  <VTextField
                    :model-value="(p.filename as string) ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    placeholder="e.g. report-2025.pdf"
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('filename', v)"
                  />
                  <div class="text-[10px] text-gray-400 mt-1">
                    Sets the suggested filename when the user saves the file
                  </div>
                </div>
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
