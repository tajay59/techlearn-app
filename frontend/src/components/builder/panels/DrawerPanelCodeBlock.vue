<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import { SHIKI_LANGS, SHIKI_THEMES } from '@/composables/useShiki'
import PanelContainerStyle from './PanelContainerStyle.vue'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as Record<string, any>)

function update(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

const tab = ref('component')

const LANGUAGE_OPTIONS = ['plaintext', ...[...SHIKI_LANGS].sort()]

const DARK_THEMES = SHIKI_THEMES.filter(t => t.dark)
const LIGHT_THEMES = SHIKI_THEMES.filter(t => !t.dark)

const LINE_HEIGHT_OPTIONS = [
  { label: '1.4 — Tight', value: '1.4' },
  { label: '1.5', value: '1.5' },
  { label: '1.6 — Default', value: '1.6' },
  { label: '1.75', value: '1.75' },
  { label: '2.0 — Spacious', value: '2.0' },
]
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
        <VExpansionPanels multiple :model-value="[0, 1, 2]">
          <!-- Language & Theme -->
          <VExpansionPanel :value="0">
            <VExpansionPanelTitle>Language &amp; Theme</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3 pb-2">
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Language</div>
                  <VAutocomplete
                    :model-value="(p.language as string) || 'plaintext'"
                    :items="LANGUAGE_OPTIONS"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('language', v)"
                  />
                </div>

                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Theme</div>
                  <VSelect
                    :model-value="(p.theme as string) || 'dark-plus'"
                    :items="[
                      { props: { disabled: true }, title: '── Dark ──', value: '__dark_header' },
                      ...DARK_THEMES.map(t => ({ title: t.label, value: t.value })),
                      { props: { disabled: true }, title: '── Light ──', value: '__light_header' },
                      ...LIGHT_THEMES.map(t => ({ title: t.label, value: t.value })),
                    ]"
                    item-title="title"
                    item-value="value"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('theme', v)"
                  />
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- Metadata -->
          <VExpansionPanel :value="1">
            <VExpansionPanelTitle>Metadata</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3 pb-2">
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">
                    Filename <span class="text-gray-400">(optional)</span>
                  </div>
                  <VTextField
                    :model-value="(p.filename as string) ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    placeholder="e.g. main.ts"
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('filename', v)"
                  />
                </div>

                <div>
                  <div class="text-[11px] text-gray-500 mb-1">
                    Highlight lines <span class="text-gray-400">(optional)</span>
                  </div>
                  <VTextField
                    :model-value="(p.highlight_lines as string) ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    placeholder="e.g. 1, 3-5, 8"
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('highlight_lines', v)"
                  />
                  <div class="text-[10px] text-gray-400 mt-1">
                    Comma-separated lines or ranges: 1, 3-5, 8
                  </div>
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- Display -->
          <VExpansionPanel :value="2">
            <VExpansionPanelTitle>Display</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-4 pb-2">
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Line height</div>
                  <VSelect
                    :model-value="(p.line_height as string) ?? '1.6'"
                    :items="LINE_HEIGHT_OPTIONS"
                    item-title="label"
                    item-value="value"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('line_height', v)"
                  />
                </div>

                <VDivider />

                <div class="space-y-1">
                  <div class="flex items-center justify-between py-1">
                    <span class="text-[13px] text-gray-700">Show line numbers</span>
                    <VSwitch
                      :model-value="(p.line_numbers ?? p.lineNumbers) !== false"
                      density="compact"
                      hide-details
                      color="primary"
                      @update:model-value="v => update('line_numbers', v)"
                      inset
                    />
                  </div>

                  <div class="flex items-center justify-between py-1">
                    <span class="text-[13px] text-gray-700">Show copy button</span>
                    <VSwitch
                      :model-value="(p.copy_button ?? p.showCopy) !== false"
                      density="compact"
                      hide-details
                      color="primary"
                      @update:model-value="v => update('copy_button', v)"
                      inset
                    />
                  </div>

                  <div class="flex items-center justify-between py-1">
                    <span class="text-[13px] text-gray-700">Wrap long lines</span>
                    <VSwitch
                      :model-value="!!p.wrap"
                      density="compact"
                      hide-details
                      color="primary"
                      @update:model-value="v => update('wrap', v)"
                      inset
                    />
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
