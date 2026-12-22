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
          <!-- Poll settings -->
          <VExpansionPanel :value="0">
            <VExpansionPanelTitle>Poll</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3 pb-2">
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Question</div>
                  <VTextarea
                    :model-value="(p.question as string) ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    rows="3"
                    placeholder="What do you think?"
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('question', v)"
                  />
                </div>

                <VDivider />

                <div class="space-y-1">
                  <div class="flex items-center justify-between py-1">
                    <div>
                      <span class="text-[13px] text-gray-700">Show results after voting</span>
                      <p class="text-[10px] text-gray-400">Display vote percentages on submit</p>
                    </div>
                    <VSwitch
                      :model-value="(p.show_results_after ?? true) !== false"
                      density="compact"
                      hide-details
                      color="primary"
                      @update:model-value="v => update('show_results_after', v)"
                      inset
                    />
                  </div>

                  <div class="flex items-center justify-between py-1">
                    <span class="text-[13px] text-gray-700">Allow multiple selection</span>
                    <VSwitch
                      :model-value="!!p.multiple"
                      density="compact"
                      hide-details
                      color="primary"
                      @update:model-value="v => update('multiple', v)"
                      inset
                    />
                  </div>
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- Options -->
          <VExpansionPanel :value="1">
            <VExpansionPanelTitle>
              Options
              <span class="ml-2 text-[11px] text-gray-400 font-normal">{{
                localOptions.length
              }}</span>
            </VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-2 pb-2">
                <!-- Empty state -->
                <p
                  v-if="localOptions.length === 0"
                  class="text-xs text-gray-400 italic text-center py-3"
                >
                  No options yet — add one below.
                </p>

                <!-- Option rows -->
                <div v-for="(opt, i) in localOptions" :key="i" class="flex items-center gap-1.5">
                  <VTextField
                    :model-value="opt"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    :placeholder="`Option ${i + 1}`"
                    class="flex-1 border rounded-lg border-neutral-300 overflow-hidden"
                    @update:model-value="v => updateOption(i, v)"
                  />
                  <button
                    class="w-6 h-6 flex items-center justify-center rounded text-gray-400 hover:text-gray-700 hover:bg-gray-100 disabled:opacity-30 transition-colors"
                    :disabled="i === 0"
                    @click="moveUp(i)"
                  >
                    <AppIcon icon="arrow_upward" class="text-[13px]" />
                  </button>
                  <button
                    class="w-6 h-6 flex items-center justify-center rounded text-gray-400 hover:text-gray-700 hover:bg-gray-100 disabled:opacity-30 transition-colors"
                    :disabled="i === localOptions.length - 1"
                    @click="moveDown(i)"
                  >
                    <AppIcon icon="arrow_downward" class="text-[13px]" />
                  </button>
                  <button
                    class="w-6 h-6 flex items-center justify-center rounded text-red-300 hover:text-red-600 hover:bg-red-50 transition-colors"
                    @click="removeOption(i)"
                  >
                    <AppIcon icon="close" class="text-[13px]" />
                  </button>
                </div>

                <!-- Add option row -->
                <div class="flex gap-1.5">
                  <VTextField
                    v-model="newOption"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    placeholder="New option…"
                    class="flex-1 border rounded-lg border-neutral-300 overflow-hidden"
                    @keydown.enter.prevent="addOption"
                  />
                  <button
                    class="px-3 py-1 rounded-lg bg-blue-500 text-white text-xs font-medium hover:bg-blue-600 transition-colors shrink-0 disabled:opacity-40"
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
