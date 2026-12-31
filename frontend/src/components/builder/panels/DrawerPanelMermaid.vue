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

const DIAGRAM_STARTERS = [
  {
    label: 'Flowchart',
    snippet:
      'flowchart TD\n  A[Start] --> B{Decision}\n  B -->|Yes| C[Result 1]\n  B -->|No| D[Result 2]',
  },
  { label: 'Sequence', snippet: 'sequenceDiagram\n  Alice->>Bob: Hello\n  Bob-->>Alice: Hi there' },
  {
    label: 'Class',
    snippet:
      'classDiagram\n  Animal <|-- Dog\n  class Animal {\n    +String name\n    +speak()\n  }',
  },
  {
    label: 'State',
    snippet: 'stateDiagram-v2\n  [*] --> Idle\n  Idle --> Running: start\n  Running --> Idle: stop',
  },
  {
    label: 'Gantt',
    snippet: 'gantt\n  title Project\n  section Phase 1\n  Task A :a1, 2024-01-01, 30d',
  },
  { label: 'Pie', snippet: 'pie title Distribution\n  "A" : 42\n  "B" : 30\n  "C" : 28' },
]

const THEME_OPTIONS = [
  { title: 'Neutral', value: 'neutral' },
  { title: 'Default', value: 'default' },
  { title: 'Dark', value: 'dark' },
  { title: 'Forest', value: 'forest' },
  { title: 'Base', value: 'base' },
]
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
        <VExpansionPanels multiple :model-value="[0, 1, 2]">
          <!-- Quick starters -->
          <VExpansionPanel :value="0">
            <VExpansionPanelTitle>Quick Starters</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="grid grid-cols-3 gap-1.5">
                <button
                  type="button"
                  class="btn btn-sm"
                  v-for="s in DIAGRAM_STARTERS"
                  :key="s.label"
                  @click="update('diagram_source', s.snippet)"
                >
                  {{ s.label }}
                </button>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- Diagram source -->
          <VExpansionPanel :value="1">
            <VExpansionPanelTitle>Diagram Source</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3">
                <VTextarea
                  :model-value="(p.diagram_source as string) ?? ''"
                  density="compact"
                  hide-details
                  rows="10"
                  placeholder="flowchart TD&#10;  A[Start] --> B[End]"
                  class="font-mono text-xs"
                  style="font-family: var(--font-mono)"
                  spellcheck="false"
                  @update:model-value="v => update('diagram_source', v)"
                />
                <div class="insp-label">
                  Supports Flowchart, Sequence, Class, State, Gantt, Pie, and more.
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- Appearance -->
          <VExpansionPanel :value="2">
            <VExpansionPanelTitle>Appearance</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3">
                <div>
                  <div class="insp-label">Theme</div>
                  <VSelect
                    aria-label="Theme"
                    :model-value="(p.theme as string) || 'neutral'"
                    :items="THEME_OPTIONS"
                    item-title="title"
                    item-value="value"
                    density="compact"
                    hide-details
                    @update:model-value="v => update('theme', v)"
                  />
                </div>

                <div>
                  <div class="insp-label">Caption <span class="text-b-muted">(optional)</span></div>
                  <VTextField
                    aria-label="Caption"
                    :model-value="(p.caption as string) ?? ''"
                    density="compact"
                    hide-details
                    placeholder="Diagram caption…"
                    @update:model-value="v => update('caption', v)"
                  />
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
