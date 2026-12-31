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

const SNIPPETS = [
  { label: 'Fraction', latex: '\\frac{a}{b}' },
  { label: 'Square root', latex: '\\sqrt{x}' },
  { label: 'nth root', latex: '\\sqrt[n]{x}' },
  { label: 'Power', latex: 'x^{2}' },
  { label: 'Subscript', latex: 'x_{i}' },
  { label: 'Sum', latex: '\\sum_{i=0}^{n} x_i' },
  { label: 'Integral', latex: '\\int_{a}^{b} f(x)\\,dx' },
  { label: 'Limit', latex: '\\lim_{x \\to \\infty}' },
  { label: 'Matrix', latex: '\\begin{pmatrix} a & b \\\\ c & d \\end{pmatrix}' },
  { label: 'Binomial', latex: '\\binom{n}{k}' },
  { label: 'Infinity', latex: '\\infty' },
  { label: 'Greek α β', latex: '\\alpha, \\beta, \\gamma' },
  { label: 'Quadratic', latex: 'x = \\frac{-b \\pm \\sqrt{b^2 - 4ac}}{2a}' },
  { label: 'E = mc²', latex: 'E = mc^2' },
]

function insertSnippet(latex: string) {
  update('latex_source', latex)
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
        <VExpansionPanels multiple :model-value="[0, 1, 2]">
          <!-- LaTeX Source -->
          <VExpansionPanel :value="0">
            <VExpansionPanelTitle>LaTeX Source</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3">
                <VTextarea
                  :model-value="(p.latex_source as string) ?? ''"
                  density="compact"
                  hide-details
                  rows="5"
                  placeholder="e.g. \frac{-b \pm \sqrt{b^2-4ac}}{2a}"
                  style="font-family: var(--font-mono); font-size: 12px"
                  spellcheck="false"
                  @update:model-value="v => update('latex_source', v)"
                />

                <SwitchRow
                  label="Display mode"
                  hint="Block-level (centred) vs. inline"
                  :on="(p.display_mode ?? true) !== false"
                  @change="v => update('display_mode', v)"
                />

                <div>
                  <div class="insp-label">Caption <span class="text-b-muted">(optional)</span></div>
                  <VTextField
                    aria-label="Caption"
                    :model-value="(p.caption as string) ?? ''"
                    density="compact"
                    hide-details
                    placeholder="Equation caption…"
                    @update:model-value="v => update('caption', v)"
                  />
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- Quick Snippets -->
          <VExpansionPanel :value="1">
            <VExpansionPanelTitle>Quick Snippets</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-1.5">
                <button
                  v-for="s in SNIPPETS"
                  :key="s.label"
                  class="w-full flex items-center justify-between px-2.5 py-1.5 rounded-brand border border-b-border hover:bg-brand/8 hover:border-brand/30 transition-colors text-left group"
                  @click="insertSnippet(s.latex)"
                >
                  <span class="text-[12px] text-b-muted group-hover:text-brand">{{ s.label }}</span>
                  <code
                    class="text-[12px] text-b-muted font-mono truncate max-w-35 group-hover:text-brand"
                    >{{ s.latex }}</code
                  >
                </button>
              </div>
              <div class="insp-hint">Click a snippet to set it as the equation source.</div>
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
