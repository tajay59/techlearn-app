<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import type { ProcedureStep } from '@/types/blocks'
import { useBuilderStore } from '@/stores/builder'
import AssetPickerDialog from '@/components/shared/AssetPickerDialog.vue'
import PanelContainerStyle from './PanelContainerStyle.vue'
import SwitchRow from './parts/SwitchRow.vue'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as Record<string, any>)
function update(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

const tab = ref('component')

// ── Local steps state ──────────────────────────────────────────────────────────

const localSteps = ref<ProcedureStep[]>(JSON.parse(JSON.stringify(p.value.steps ?? [])))
const expandedSteps = ref<number[]>([])

// Single shared asset picker — tracks which step index is being edited
const assetPickerStepIdx = ref<number | null>(null)
const assetPickerOpen = computed(() => assetPickerStepIdx.value !== null)
const assetPickerCurrent = computed(() =>
  assetPickerStepIdx.value !== null
    ? localSteps.value[assetPickerStepIdx.value]?.image_asset_id || undefined
    : undefined,
)

function pushSteps() {
  update('steps', JSON.parse(JSON.stringify(localSteps.value)))
}

function addStep() {
  const step: ProcedureStep = {
    id: `step_${Math.random().toString(36).slice(2, 10)}`,
    title: '',
    body: '',
    callout_type: 'none',
    callout_text: '',
    image_asset_id: '',
    image_caption: '',
  }
  localSteps.value.push(step)
  expandedSteps.value = [localSteps.value.length - 1]
  pushSteps()
}

function removeStep(idx: number) {
  localSteps.value.splice(idx, 1)
  pushSteps()
}

function moveStep(idx: number, dir: -1 | 1) {
  const target = idx + dir
  if (target < 0 || target >= localSteps.value.length) return
  ;[localSteps.value[idx], localSteps.value[target]] = [
    localSteps.value[target],
    localSteps.value[idx],
  ]
  pushSteps()
}

function updateStepField(idx: number, key: keyof ProcedureStep, value: string) {
  ;(localSteps.value[idx] as any)[key] = value
  pushSteps()
}

// ── Options ────────────────────────────────────────────────────────────────────

const CALLOUT_TYPES = [
  { value: 'none', label: 'None', color: 'gray' },
  { value: 'info', label: 'Info', color: 'blue' },
  { value: 'tip', label: 'Tip', color: 'green' },
  { value: 'warning', label: 'Warning', color: 'orange' },
  { value: 'danger', label: 'Danger', color: 'red' },
]

const SIZES = [
  { value: 'small', label: 'S' },
  { value: 'default', label: 'M' },
  { value: 'large', label: 'L' },
]

const DENSITIES = [
  { value: 'compact', label: 'Compact' },
  { value: 'comfortable', label: 'Comfortable' },
  { value: 'default', label: 'Default' },
]
</script>

<template>
  <VSheet class="flex flex-col h-full" color="transparent">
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
          <!-- ── Settings ── -->
          <VExpansionPanel :value="0">
            <VExpansionPanelTitle>Settings</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3">
                <!-- Title -->
                <div>
                  <div class="insp-label">Procedure title</div>
                  <VTextField
                    aria-label="Procedure title"
                    :model-value="p.title ?? ''"
                    density="compact"
                    hide-details
                    placeholder="e.g. Soldering the headers"
                    @update:model-value="v => update('title', v || undefined)"
                  />
                </div>

                <VDivider />

                <!-- Display -->
                <div class="insp-group">Display</div>

                <SwitchRow
                  label="Show step numbers"
                  :on="p.numbered !== false"
                  @change="v => update('numbered', v ? undefined : false)"
                />

                <SwitchRow
                  label="Show connector line"
                  :on="p.connector !== false"
                  @change="v => update('connector', v ? undefined : false)"
                />

                <div v-if="p.connector !== false">
                  <div class="insp-label">Connector colour</div>
                  <VTextField
                    aria-label="Connector colour"
                    :model-value="p.connector_color ?? ''"
                    density="compact"
                    hide-details
                    placeholder="grey-lighten-2"
                    @update:model-value="v => update('connector_color', v || undefined)"
                  >
                    <template v-if="p.connector_color" #append-inner>
                      <span
                        class="w-4 h-4 rounded-full border border-white shadow shrink-0"
                        :style="
                          p.connector_color?.startsWith('#')
                            ? { background: p.connector_color }
                            : { background: `rgb(var(--v-theme-${p.connector_color}))` }
                        "
                      />
                    </template>
                  </VTextField>
                </div>

                <div>
                  <div class="insp-label">Step dot colour</div>
                  <VTextField
                    aria-label="Step dot colour"
                    :model-value="p.step_color ?? ''"
                    density="compact"
                    hide-details
                    placeholder="primary"
                    @update:model-value="v => update('step_color', v || undefined)"
                  >
                    <template v-if="p.step_color" #append-inner>
                      <span
                        class="w-4 h-4 rounded-full border border-white shadow shrink-0"
                        :style="
                          p.step_color?.startsWith('#')
                            ? { background: p.step_color }
                            : { background: `rgb(var(--v-theme-${p.step_color}))` }
                        "
                      />
                    </template>
                  </VTextField>
                </div>

                <div>
                  <div class="insp-label">Dot size</div>
                  <div class="insp-toggle" role="group" aria-label="Dot size">
                    <button
                      type="button"
                      v-for="sz in SIZES"
                      :key="sz.value"
                      :aria-pressed="(p.step_size ?? 'default') === sz.value"
                      @click="update('step_size', sz.value === 'default' ? undefined : sz.value)"
                    >
                      {{ sz.label }}
                    </button>
                  </div>
                </div>

                <div>
                  <div class="insp-label">Density</div>
                  <div class="insp-toggle" role="group" aria-label="Density">
                    <button
                      type="button"
                      v-for="d in DENSITIES"
                      :key="d.value"
                      :aria-pressed="(p.density ?? 'default') === d.value"
                      @click="update('density', d.value === 'default' ? undefined : d.value)"
                    >
                      {{ d.label }}
                    </button>
                  </div>
                </div>

                <VDivider />

                <!-- Behaviour -->
                <div class="insp-group">Behaviour</div>

                <SwitchRow
                  label="Allow check-off"
                  hint="Learners can mark steps as done"
                  :on="p.allow_check_off !== false"
                  @change="v => update('allow_check_off', v ? undefined : false)"
                />

                <template v-if="p.allow_check_off !== false">
                  <SwitchRow
                    label="Require in order"
                    hint="Lock each step until the previous is done"
                    :on="!!p.require_in_order"
                    @change="v => update('require_in_order', v || undefined)"
                  />

                  <SwitchRow
                    label="Show progress bar"
                    hint="X of Y steps complete"
                    :on="p.show_progress !== false"
                    @change="v => update('show_progress', v ? undefined : false)"
                  />

                  <SwitchRow
                    label="Persist progress"
                    hint="Save to backend for logged-in users"
                    :on="p.persist_progress !== false"
                    @change="v => update('persist_progress', v ? undefined : false)"
                  />
                </template>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- ── Steps ── -->
          <VExpansionPanel :value="1">
            <VExpansionPanelTitle>
              Steps<span class="insp-count">{{ localSteps.length }}</span>
            </VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-2">
                <VExpansionPanels v-model="expandedSteps" multiple variant="accordion">
                  <VExpansionPanel
                    v-for="(step, idx) in localSteps"
                    :key="step.id"
                    :value="idx"
                    elevation="0"
                    class="border border-b-border rounded-brand mb-1 overflow-hidden"
                  >
                    <VExpansionPanelTitle class="py-2 px-3 min-h-0">
                      <div class="flex items-center gap-2 flex-1 min-w-0">
                        <span class="text-[12px] font-bold text-b-muted shrink-0">{{
                          idx + 1
                        }}</span>
                        <span class="text-[12px] text-b-ink2 truncate">{{
                          step.title || 'Untitled step'
                        }}</span>
                      </div>
                    </VExpansionPanelTitle>
                    <VExpansionPanelText>
                      <div class="space-y-2.5">
                        <!-- Title -->
                        <div>
                          <div class="insp-label">Title</div>
                          <VTextField
                            aria-label="Title"
                            :model-value="step.title"
                            density="compact"
                            hide-details
                            placeholder="Step title…"
                            @update:model-value="v => updateStepField(idx, 'title', v)"
                          />
                        </div>

                        <!-- Body -->
                        <div>
                          <div class="insp-label">Description</div>
                          <VTextarea
                            aria-label="Description"
                            :model-value="step.body ?? ''"
                            density="compact"
                            hide-details
                            rows="2"
                            auto-grow
                            placeholder="Describe this step…"
                            @update:model-value="v => updateStepField(idx, 'body', v)"
                          />
                        </div>

                        <!-- Callout type -->
                        <div>
                          <div class="insp-label">Callout type</div>
                          <div class="insp-toggle" role="group" aria-label="Callout type">
                            <button
                              type="button"
                              v-for="ct in CALLOUT_TYPES"
                              :key="ct.value"
                              :aria-pressed="(step.callout_type ?? 'none') === ct.value"
                              @click="updateStepField(idx, 'callout_type', ct.value)"
                            >
                              {{ ct.label }}
                            </button>
                          </div>
                        </div>

                        <!-- Callout text -->
                        <div v-if="step.callout_type && step.callout_type !== 'none'">
                          <div class="insp-label">Callout text</div>
                          <VTextarea
                            aria-label="Callout text"
                            :model-value="step.callout_text ?? ''"
                            density="compact"
                            hide-details
                            rows="2"
                            auto-grow
                            placeholder="Callout message…"
                            @update:model-value="v => updateStepField(idx, 'callout_text', v)"
                          />
                        </div>

                        <!-- Image -->
                        <div>
                          <div class="insp-label">Image</div>
                          <div v-if="step.image_asset_id" class="mb-2">
                            <img
                              :src="`/media/${step.image_asset_id}`"
                              class="w-full rounded-brand object-cover border border-b-border"
                              style="max-height: 120px"
                            />
                          </div>
                          <button
                            type="button"
                            class="btn btn-sm w-full"
                            @click="assetPickerStepIdx = idx"
                          >
                            <AppIcon icon="image" size="16" />{{
                              step.image_asset_id ? 'Change image…' : 'Choose image…'
                            }}
                          </button>
                          <button
                            type="button"
                            class="insp-action"
                            v-if="step.image_asset_id"
                            @click="updateStepField(idx, 'image_asset_id', '')"
                          >
                            Remove image
                          </button>
                        </div>

                        <!-- Image caption -->
                        <div v-if="step.image_asset_id">
                          <div class="insp-label">Image caption</div>
                          <VTextField
                            aria-label="Image caption"
                            :model-value="step.image_caption ?? ''"
                            density="compact"
                            hide-details
                            placeholder="Optional caption…"
                            @update:model-value="v => updateStepField(idx, 'image_caption', v)"
                          />
                        </div>

                        <!-- Step actions -->
                        <div class="flex items-center justify-between pt-1">
                          <div class="flex gap-1">
                            <button
                              type="button"
                              class="insp-icon"
                              title="Move up"
                              aria-label="Move up"
                              :disabled="idx === 0"
                              @click="moveStep(idx, -1)"
                            >
                              <AppIcon icon="arrow_upward" size="16" />
                            </button>
                            <button
                              type="button"
                              class="insp-icon"
                              title="Move down"
                              aria-label="Move down"
                              :disabled="idx === localSteps.length - 1"
                              @click="moveStep(idx, 1)"
                            >
                              <AppIcon icon="arrow_downward" size="16" />
                            </button>
                          </div>
                          <button
                            type="button"
                            class="insp-action insp-danger"
                            @click="removeStep(idx)"
                          >
                            Remove
                          </button>
                        </div>
                      </div>
                    </VExpansionPanelText>
                  </VExpansionPanel>
                </VExpansionPanels>

                <!-- Add step -->
                <button type="button" class="add-row" @click="addStep">
                  <AppIcon icon="add" size="16" />Add step
                </button>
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

    <!-- Single shared asset picker for all steps -->
    <AssetPickerDialog
      :model-value="assetPickerOpen"
      :types="['image']"
      :current-value="assetPickerCurrent"
      :tutorial-id="builder.tutorialId ?? undefined"
      :block-id="block.id"
      @update:model-value="
        v => {
          if (!v) assetPickerStepIdx = null
        }
      "
      @select="
        id => {
          if (assetPickerStepIdx !== null) updateStepField(assetPickerStepIdx, 'image_asset_id', id)
          assetPickerStepIdx = null
        }
      "
    />
  </VSheet>
</template>
