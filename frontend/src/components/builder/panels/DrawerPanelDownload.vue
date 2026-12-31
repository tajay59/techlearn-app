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
    <VTabs v-model="tab" density="compact" class="shrink-0 border-b border-b-border">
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
              <div class="space-y-3">
                <!-- Asset picker -->
                <div>
                  <div class="insp-label">Library asset</div>
                  <div class="flex gap-2 items-center">
                    <div
                      class="flex-1 text-xs text-b-muted truncate bg-b-surface border border-b-border rounded-brand px-3 py-2 min-h-8.5"
                    >
                      {{ p.asset_id || 'No file selected' }}
                    </div>
                    <button
                      type="button"
                      class="btn btn-sm shrink-0"
                      @click="assetPickerOpen = true"
                    >
                      Browse
                    </button>
                    <button
                      v-if="p.asset_id"
                      type="button"
                      class="insp-icon insp-remove"
                      title="Clear file"
                      aria-label="Clear file"
                      @click="update('asset_id', '')"
                    >
                      <AppIcon icon="close" size="16" />
                    </button>
                  </div>
                  <AssetPickerDialog
                    v-model="assetPickerOpen"
                    :current-value="p.asset_id || undefined"
                    :tutorial-id="builder.tutorialId ?? undefined"
                    :block-id="block.id"
                    @select="onAssetSelect"
                  />
                </div>

                <div class="flex items-center gap-2 text-[12px] text-b-muted">
                  <div class="flex-1 h-px bg-b-surface2" />
                  <span>or URL</span>
                  <div class="flex-1 h-px bg-b-surface2" />
                </div>

                <!-- URL field -->
                <div>
                  <div class="insp-label">Direct URL</div>
                  <VTextField
                    aria-label="Direct URL"
                    :model-value="(p.src as string) ?? ''"
                    density="compact"
                    hide-details
                    placeholder="https://…"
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
              <div class="space-y-3">
                <div>
                  <div class="insp-label">Button label</div>
                  <VTextField
                    aria-label="Button label"
                    :model-value="(p.label as string) ?? ''"
                    density="compact"
                    hide-details
                    placeholder="Download"
                    @update:model-value="v => update('label', v)"
                  />
                </div>

                <div>
                  <div class="insp-label">
                    Description <span class="text-b-muted">(optional)</span>
                  </div>
                  <VTextarea
                    aria-label="Description"
                    :model-value="(p.description as string) ?? ''"
                    density="compact"
                    hide-details
                    rows="2"
                    auto-grow
                    placeholder="A short description of the file…"
                    @update:model-value="v => update('description', v)"
                  />
                </div>

                <div>
                  <div class="insp-label">
                    File size hint <span class="text-b-muted">(optional)</span>
                  </div>
                  <VTextField
                    aria-label="File size hint"
                    :model-value="(p.sizeHint as string) ?? ''"
                    density="compact"
                    hide-details
                    placeholder="e.g. 2.4 MB"
                    @update:model-value="v => update('sizeHint', v)"
                  />
                </div>

                <div>
                  <div class="insp-label">
                    Filename override <span class="text-b-muted">(optional)</span>
                  </div>
                  <VTextField
                    aria-label="Filename override"
                    :model-value="(p.filename as string) ?? ''"
                    density="compact"
                    hide-details
                    placeholder="e.g. report-2025.pdf"
                    @update:model-value="v => update('filename', v)"
                  />
                  <div class="insp-hint">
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
