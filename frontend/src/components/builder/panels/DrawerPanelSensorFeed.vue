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
const openSections = ref(['connection', 'display'])

const newTopic = ref('')

function topics(): string[] {
  return Array.isArray(p.value.topics) ? p.value.topics : []
}

function addTopic() {
  const t = newTopic.value.trim()
  if (!t || topics().includes(t)) return
  update('topics', [...topics(), t])
  newTopic.value = ''
}

function removeTopic(i: number) {
  update(
    'topics',
    topics().filter((_, idx) => idx !== i),
  )
}
</script>

<template>
  <VSheet>
    <VTabs v-model="tab" color="primary">
      <VTab value="component">Component</VTab>
      <VTab value="container">Container</VTab>
    </VTabs>
    <VDivider />

    <VTabsWindow v-model="tab">
      <!-- ══════════════════════════════════════════════
            COMPONENT TAB
      ══════════════════════════════════════════════ -->
      <VTabsWindowItem value="component">
        <VSheet>
          <VExpansionPanels v-model="openSections" multiple>
            <!-- Connection -->
            <VExpansionPanel value="connection">
              <VExpansionPanelTitle>Connection</VExpansionPanelTitle>
              <VExpansionPanelText>
                <div class="space-y-3 px-4 pb-4 pt-1">
                  <div>
                    <div class="text-[11px] text-gray-500 mb-1">Broker ID</div>
                    <VTextField
                      :model-value="p.brokerId ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      class="border rounded-xl border-neutral-300 overflow-hidden font-mono"
                      placeholder="broker-uuid"
                      @update:model-value="v => update('brokerId', v)"
                    />
                  </div>

                  <div>
                    <div class="text-[11px] text-gray-500 mb-1">Topics</div>

                    <!-- Existing topics -->
                    <div class="space-y-1.5 mb-2">
                      <div
                        v-for="(topic, i) in topics()"
                        :key="i"
                        class="flex items-center gap-2 bg-gray-50 rounded-lg px-2 py-1.5"
                      >
                        <span class="flex-1 text-xs font-mono text-gray-700 truncate">{{
                          topic
                        }}</span>
                        <button
                          class="text-red-400 hover:text-red-600 shrink-0"
                          @click="removeTopic(i)"
                        >
                          <AppIcon icon="close" class="text-[13px]" />
                        </button>
                      </div>
                      <p v-if="!topics().length" class="text-[11px] text-gray-400 text-center py-1">
                        No topics added
                      </p>
                    </div>

                    <!-- Add topic -->
                    <div class="flex gap-1.5">
                      <VTextField
                        v-model="newTopic"
                        density="compact"
                        variant="solo-inverted"
                        flat
                        hide-details
                        class="border rounded-xl border-neutral-300 overflow-hidden font-mono flex-1"
                        placeholder="sensors/+/data"
                        @keydown.enter.prevent="addTopic"
                      />
                      <VBtn
                        color="primary"
                        size="small"
                        variant="tonal"
                        class="shrink-0"
                        @click="addTopic"
                        >Add</VBtn
                      >
                    </div>
                  </div>

                  <div>
                    <div class="text-[11px] text-gray-500 mb-1">
                      JSON value key <span class="text-gray-400">(optional)</span>
                    </div>
                    <VTextField
                      :model-value="p.valueKey ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      class="border rounded-xl border-neutral-300 overflow-hidden font-mono"
                      placeholder="value"
                      @update:model-value="v => update('valueKey', v || undefined)"
                    />
                    <p class="text-[10px] text-gray-400 mt-1">
                      If messages are JSON, extract this key from every topic
                    </p>
                  </div>
                </div>
              </VExpansionPanelText>
            </VExpansionPanel>

            <!-- Display -->
            <VExpansionPanel value="display">
              <VExpansionPanelTitle>Display</VExpansionPanelTitle>
              <VExpansionPanelText>
                <div class="space-y-3 px-4 pb-4 pt-1">
                  <div>
                    <div class="text-[11px] text-gray-500 mb-1">
                      Title <span class="text-gray-400">(optional)</span>
                    </div>
                    <VTextField
                      :model-value="p.title ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      class="border rounded-xl border-neutral-300 overflow-hidden"
                      placeholder="Live Sensor Data"
                      @update:model-value="v => update('title', v || undefined)"
                    />
                  </div>

                  <div>
                    <div class="text-[11px] text-gray-500 mb-1">Display mode</div>
                    <VBtnToggle
                      :model-value="p.displayMode ?? 'table'"
                      mandatory
                      density="compact"
                      variant="outlined"
                      divided
                      rounded="lg"
                      class="w-full"
                      @update:model-value="v => update('displayMode', v)"
                    >
                      <VBtn value="table" class="flex-1">Table</VBtn>
                      <VBtn value="cards" class="flex-1">Cards</VBtn>
                      <VBtn value="raw" class="flex-1">Raw</VBtn>
                    </VBtnToggle>
                  </div>

                  <div class="flex items-center justify-between">
                    <div class="text-[11px] text-gray-500">Show timestamps</div>
                    <VSwitch
                      :model-value="p.showTimestamps !== false"
                      density="compact"
                      color="primary"
                      inset
                      hide-details
                      @update:model-value="v => update('showTimestamps', v)"
                    />
                  </div>

                  <div v-if="(p.displayMode ?? 'table') === 'raw'">
                    <div class="text-[11px] text-gray-500 mb-1">Max messages to show</div>
                    <VTextField
                      :model-value="String(p.maxMessages ?? 50)"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      class="border rounded-xl border-neutral-300 overflow-hidden"
                      type="number"
                      min="1"
                      max="500"
                      @update:model-value="v => update('maxMessages', Number(v))"
                    />
                  </div>
                </div>
              </VExpansionPanelText>
            </VExpansionPanel>
          </VExpansionPanels>
        </VSheet>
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
