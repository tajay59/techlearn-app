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
          <!-- LaTeX Source -->
          <VExpansionPanel :value="0">
            <VExpansionPanelTitle>LaTeX Source</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3 pb-2">
                <VTextarea
                  :model-value="(p.latex_source as string) ?? ''"
                  density="compact"
                  variant="solo-inverted"
                  flat
                  hide-details
                  rows="5"
                  placeholder="e.g. \frac{-b \pm \sqrt{b^2-4ac}}{2a}"
                  class="border rounded-xl border-neutral-300 overflow-hidden"
                  style="font-family: var(--font-mono); font-size: 12px"
                  spellcheck="false"
                  @update:model-value="v => update('latex_source', v)"
                />

                <div class="flex items-center justify-between py-1">
                  <div>
                    <span class="text-[13px] text-gray-700">Display mode</span>
                    <p class="text-[10px] text-gray-400">Block-level (centred) vs. inline</p>
                  </div>
                  <VSwitch
                    :model-value="(p.display_mode ?? true) !== false"
                    density="compact"
                    hide-details
                    color="primary"
                    @update:model-value="v => update('display_mode', v)"
                    inset
                  />
                </div>

                <div>
                  <div class="text-[11px] text-gray-500 mb-1">
                    Caption <span class="text-gray-400">(optional)</span>
                  </div>
                  <VTextField
                    :model-value="(p.caption as string) ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    placeholder="Equation caption…"
                    class="border rounded-xl border-neutral-300 overflow-hidden"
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
              <div class="space-y-1.5 pb-2">
                <button
                  v-for="s in SNIPPETS"
                  :key="s.label"
                  class="w-full flex items-center justify-between px-2.5 py-1.5 rounded-lg border border-gray-200 hover:bg-blue-50 hover:border-blue-200 transition-colors text-left group"
                  @click="insertSnippet(s.latex)"
                >
                  <span class="text-[11px] text-gray-600 group-hover:text-blue-700">{{
                    s.label
                  }}</span>
                  <code
                    class="text-[10px] text-gray-400 font-mono truncate max-w-35 group-hover:text-blue-500"
                    >{{ s.latex }}</code
                  >
                </button>
              </div>
              <div class="text-[10px] text-gray-400 mt-1">
                Click a snippet to set it as the equation source.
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
