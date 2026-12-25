<template>
  <VSheet class="flex-1 overflow-y-auto flex flex-col">
    <VTabs v-model="tab" color="primary" density="compact">
      <VTab value="component">Component</VTab>
      <VTab value="container">Container</VTab>
    </VTabs>
    <VDivider />

    <VTabsWindow v-model="tab" class="flex-1">
      <!-- ══════════════════════════════════════════════
            COMPONENT TAB
      ══════════════════════════════════════════════ -->
      <VTabsWindowItem value="component" class="flex flex-col">
        <!-- Level selector (standalone, affects whole block) -->
        <div class="px-4 pt-4 pb-3">
          <div class="insp-label">Heading level</div>
          <ChoiceBar
            label="Heading level"
            :model-value="p.level ?? 'h2'"
            :options="HEADING_LEVEL_OPTIONS"
            @update:model-value="v => update('level', v)"
          />
        </div>

        <VDivider />

        <!-- Number + Title expansion panels -->
        <VExpansionPanels v-model="openSections" multiple variant="accordion">
          <!-- Number -->
          <VExpansionPanel value="number">
            <VExpansionPanelTitle>Number</VExpansionPanelTitle>
            <VExpansionPanelText>
              <TitleConfigPanel
                :blockId="block.id"
                configKey="numberConfig"
                label="Number"
                :modelValue="p.numberConfig"
                :textValue="p.number ?? '01'"
                :onTextChange="(v: string) => update('number', v)"
                @update:modelValue="v => update('numberConfig', v)"
              />
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- Section Title -->
          <VExpansionPanel value="title">
            <VExpansionPanelTitle>Section title</VExpansionPanelTitle>
            <VExpansionPanelText>
              <TitleConfigPanel
                :blockId="block.id"
                configKey="textConfig"
                label="Section title"
                :modelValue="p.textConfig"
                :textValue="p.text ?? ''"
                :onTextChange="(v: string) => update('text', v)"
                @update:modelValue="v => update('textConfig', v)"
              />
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

<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import TitleConfigPanel from './TitleConfigPanel.vue'
import PanelContainerStyle from './PanelContainerStyle.vue'
import ChoiceBar from './parts/ChoiceBar.vue'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as Record<string, any>)

function update(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

// ── Tab & accordion state ──────────────────────────────────────────────────
const tab = ref('component')
const openSections = ref<string[]>(['number', 'title'])

const HEADING_LEVEL_OPTIONS = [
  { value: 'h2', label: 'H2' },
  { value: 'h3', label: 'H3' },
] as const
</script>
