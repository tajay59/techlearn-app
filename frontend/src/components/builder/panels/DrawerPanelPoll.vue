<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import type { PollProps } from '@/types/blocks'
import {
  newOptionId,
  pollOptions,
  resultsVisibility,
  storedOptions,
  type PollOption,
  type ResultsVisibility,
  MAX_POLL_OPTIONS,
} from '@/utils/poll'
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

// Every option keeps its ID, so that votes stay with it when it is moved or
// reworded.
const localOptions = ref<PollOption[]>(pollOptions(props.block.props as PollProps))
const newOption = ref('')
const isFull = computed(() => localOptions.value.length >= MAX_POLL_OPTIONS)

function pushOptions() {
  for (const [key, value] of Object.entries(storedOptions(localOptions.value))) update(key, value)
}

function addOption() {
  const text = newOption.value.trim()
  if (!text || isFull.value) return
  localOptions.value.push({ id: newOptionId(), text })
  newOption.value = ''
  pushOptions()
}

function removeOption(i: number) {
  localOptions.value.splice(i, 1)
  pushOptions()
}

function move(i: number, by: -1 | 1) {
  const options = localOptions.value
  if (!options[i + by]) return
  ;[options[i], options[i + by]] = [options[i + by], options[i]]
  pushOptions()
}

function updateOption(i: number, text: string) {
  localOptions.value[i].text = text
  pushOptions()
}

// ── Results ────────────────────────────────────────────────────────────────────

const VISIBILITY = [
  { value: 'everyone', title: 'Everyone' },
  { value: 'voters', title: 'People who have voted' },
  { value: 'nobody', title: 'Nobody' },
]

function setVisibility(value: ResultsVisibility) {
  update('results_visibility', value)
  update('show_results_after', value !== 'nobody') // for the previous release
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
                  <div class="insp-label">Who sees the results</div>
                  <VSelect
                    aria-label="Who sees the results"
                    :model-value="resultsVisibility(block.props as PollProps)"
                    :items="VISIBILITY"
                    density="compact"
                    hide-details
                    @update:model-value="setVisibility"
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
                <div
                  v-for="(opt, i) in localOptions"
                  :key="opt.id"
                  class="flex items-center gap-1.5"
                >
                  <VTextField
                    :model-value="opt.text"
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
                    @click="move(i, -1)"
                  >
                    <AppIcon icon="arrow_upward" size="16" />
                  </button>
                  <button
                    type="button"
                    class="insp-icon"
                    title="Move down"
                    aria-label="Move down"
                    :disabled="i === localOptions.length - 1"
                    @click="move(i, 1)"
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
                    :placeholder="isFull ? `At most ${MAX_POLL_OPTIONS} options` : 'New option…'"
                    :disabled="isFull"
                    class="flex-1"
                    @keydown.enter.prevent="addOption"
                  />
                  <button
                    class="px-3 py-1 rounded-brand bg-brand text-brand-on text-xs font-medium hover:bg-brand transition-colors shrink-0 disabled:opacity-40"
                    :disabled="isFull || !newOption.trim()"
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
