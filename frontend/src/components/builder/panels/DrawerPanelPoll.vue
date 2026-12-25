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

// ── Options state ──────────────────────────────────────────────────────────────

const localOptions = ref<string[]>(JSON.parse(JSON.stringify(p.value.options ?? [])))
const newOption = ref('')

function pushOptions() {
  update('options', [...localOptions.value])
}

function addOption() {
  const text = newOption.value.trim()
  if (!text) return
  localOptions.value.push(text)
  newOption.value = ''
  pushOptions()
}

function removeOption(i: number) {
  localOptions.value.splice(i, 1)
  pushOptions()
}

function moveUp(i: number) {
  if (i === 0) return
  ;[localOptions.value[i - 1], localOptions.value[i]] = [
    localOptions.value[i],
    localOptions.value[i - 1],
  ]
  pushOptions()
}

function moveDown(i: number) {
  if (i >= localOptions.value.length - 1) return
  ;[localOptions.value[i], localOptions.value[i + 1]] = [
    localOptions.value[i + 1],
    localOptions.value[i],
  ]
  pushOptions()
}

function updateOption(i: number, text: string) {
  localOptions.value[i] = text
  pushOptions()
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
          <!-- Poll settings -->
          <VExpansionPanel :value="0">
            <VExpansionPanelTitle>Poll</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3">
                <div>
                  <div class="insp-label">Question</div>
                  <VTextarea
                    aria-label="Question"
                    :model-value="(p.question as string) ?? ''"
                    density="compact"
                    hide-details
                    rows="3"
                    placeholder="What do you think?"
                    @update:model-value="v => update('question', v)"
                  />
                </div>

                <VDivider />

                <div class="space-y-1">
                  <SwitchRow
                    label="Show results after voting"
                    hint="Display vote percentages on submit"
                    :on="(p.show_results_after ?? true) !== false"
                    @change="v => update('show_results_after', v)"
                  />

                  <SwitchRow
                    label="Allow multiple selection"
                    :on="!!p.multiple"
                    @change="v => update('multiple', v)"
                  />
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- Options -->
          <VExpansionPanel :value="1">
            <VExpansionPanelTitle>
              Options
              <span class="ml-2 text-[12px] text-b-muted font-normal">{{
                localOptions.length
              }}</span>
            </VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-2">
                <!-- Empty state -->
                <p
                  v-if="localOptions.length === 0"
                  class="text-xs text-b-muted italic text-center py-3"
                >
                  No options yet — add one below.
                </p>

                <!-- Option rows -->
                <div v-for="(opt, i) in localOptions" :key="i" class="flex items-center gap-1.5">
                  <VTextField
                    :model-value="opt"
                    density="compact"
                    hide-details
                    :placeholder="`Option ${i + 1}`"
                    class="flex-1"
                    @update:model-value="v => updateOption(i, v)"
                  />
                  <button
                    type="button"
                    class="insp-icon"
                    title="Move up"
                    aria-label="Move up"
                    :disabled="i === 0"
                    @click="moveUp(i)"
                  >
                    <AppIcon icon="arrow_upward" size="16" />
                  </button>
                  <button
                    type="button"
                    class="insp-icon"
                    title="Move down"
                    aria-label="Move down"
                    :disabled="i === localOptions.length - 1"
                    @click="moveDown(i)"
                  >
                    <AppIcon icon="arrow_downward" size="16" />
                  </button>
                  <button
                    type="button"
                    class="insp-icon insp-remove"
                    title="Remove option"
                    aria-label="Remove option"
                    @click="removeOption(i)"
                  >
                    <AppIcon icon="close" size="16" />
                  </button>
                </div>

                <!-- Add option row -->
                <div class="flex gap-1.5">
                  <VTextField
                    v-model="newOption"
                    density="compact"
                    hide-details
                    placeholder="New option…"
                    class="flex-1"
                    @keydown.enter.prevent="addOption"
                  />
                  <button
                    class="px-3 py-1 rounded-brand bg-brand text-brand-on text-xs font-medium hover:bg-brand transition-colors shrink-0 disabled:opacity-40"
                    :disabled="!newOption.trim()"
                    @click="addOption"
                  >
                    Add
                  </button>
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
