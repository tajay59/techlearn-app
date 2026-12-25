<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import PanelContainerStyle from './PanelContainerStyle.vue'
import ChoiceBar from './parts/ChoiceBar.vue'
import SwitchRow from './parts/SwitchRow.vue'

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

const DISPLAY_MODE_OPTIONS = [
  { value: 'table', label: 'Table' },
  { value: 'cards', label: 'Cards' },
  { value: 'raw', label: 'Raw' },
] as const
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
                <div class="space-y-3">
                  <div>
                    <div class="insp-label">Broker ID</div>
                    <VTextField
                      aria-label="Broker ID"
                      :model-value="p.brokerId ?? ''"
                      density="compact"
                      hide-details
                      class="font-mono"
                      placeholder="broker-uuid"
                      @update:model-value="v => update('brokerId', v)"
                    />
                  </div>

                  <div>
                    <div class="insp-label">Topics</div>

                    <!-- Existing topics -->
                    <div class="space-y-1.5 mb-2">
                      <div
                        v-for="(topic, i) in topics()"
                        :key="i"
                        class="flex items-center gap-2 bg-b-surface rounded-brand px-2 py-1.5"
                      >
                        <span class="flex-1 text-xs font-mono text-b-ink2 truncate">{{
                          topic
                        }}</span>
                        <button
                          type="button"
                          class="insp-icon insp-remove"
                          title="Remove topic"
                          aria-label="Remove topic"
                          @click="removeTopic(i)"
                        >
                          <AppIcon icon="close" size="16" />
                        </button>
                      </div>
                      <p v-if="!topics().length" class="text-[12px] text-b-muted text-center py-1">
                        No topics added
                      </p>
                    </div>

                    <!-- Add topic -->
                    <div class="flex gap-1.5">
                      <VTextField
                        aria-label="Topics"
                        v-model="newTopic"
                        density="compact"
                        hide-details
                        class="font-mono flex-1"
                        placeholder="sensors/+/data"
                        @keydown.enter.prevent="addTopic"
                      />
                      <button type="button" class="btn btn-sm shrink-0" @click="addTopic">
                        Add
                      </button>
                    </div>
                  </div>

                  <div>
                    <div class="insp-label">
                      JSON value key <span class="text-b-muted">(optional)</span>
                    </div>
                    <VTextField
                      aria-label="JSON value key"
                      :model-value="p.valueKey ?? ''"
                      density="compact"
                      hide-details
                      class="font-mono"
                      placeholder="value"
                      @update:model-value="v => update('valueKey', v || undefined)"
                    />
                    <p class="insp-hint">If messages are JSON, extract this key from every topic</p>
                  </div>
                </div>
              </VExpansionPanelText>
            </VExpansionPanel>

            <!-- Display -->
            <VExpansionPanel value="display">
              <VExpansionPanelTitle>Display</VExpansionPanelTitle>
              <VExpansionPanelText>
                <div class="space-y-3">
                  <div>
                    <div class="insp-label">Title <span class="text-b-muted">(optional)</span></div>
                    <VTextField
                      aria-label="Title"
                      :model-value="p.title ?? ''"
                      density="compact"
                      hide-details
                      placeholder="Live Sensor Data"
                      @update:model-value="v => update('title', v || undefined)"
                    />
                  </div>

                  <div>
                    <div class="insp-label">Display mode</div>
                    <ChoiceBar
                      label="Display mode"
                      :model-value="p.displayMode ?? 'table'"
                      :options="DISPLAY_MODE_OPTIONS"
                      @update:model-value="v => update('displayMode', v)"
                    />
                  </div>

                  <SwitchRow
                    label="Show timestamps"
                    :on="p.showTimestamps !== false"
                    @change="v => update('showTimestamps', v)"
                  />

                  <div v-if="(p.displayMode ?? 'table') === 'raw'">
                    <div class="insp-label">Max messages to show</div>
                    <VTextField
                      aria-label="Max messages to show"
                      :model-value="String(p.maxMessages ?? 50)"
                      density="compact"
                      hide-details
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
