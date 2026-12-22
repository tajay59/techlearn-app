<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import type { ProcedureStep } from '@/types/blocks'
import { useBuilderStore } from '@/stores/builder'
import AssetPickerDialog from '@/components/shared/AssetPickerDialog.vue'
import PanelContainerStyle from './PanelContainerStyle.vue'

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
          <!-- ── Settings ── -->
          <VExpansionPanel :value="0">
            <VExpansionPanelTitle>Settings</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3 pb-2">
                <!-- Title -->
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Procedure title</div>
                  <VTextField
                    :model-value="p.title ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    placeholder="e.g. Soldering the headers"
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('title', v || undefined)"
                  />
                </div>

                <VDivider />

                <!-- Display -->
                <div class="text-[11px] font-semibold text-gray-400 uppercase tracking-wide">
                  Display
                </div>

                <div class="flex items-center justify-between py-0.5">
                  <span class="text-[13px] text-gray-700">Show step numbers</span>
                  <VSwitch
                    :model-value="p.numbered !== false"
                    density="compact"
                    hide-details
                    color="primary"
                    @update:model-value="v => update('numbered', v ? undefined : false)"
                    inset
                  />
                </div>

                <div class="flex items-center justify-between py-0.5">
                  <span class="text-[13px] text-gray-700">Show connector line</span>
                  <VSwitch
                    :model-value="p.connector !== false"
                    density="compact"
                    hide-details
                    color="primary"
                    @update:model-value="v => update('connector', v ? undefined : false)"
                    inset
                  />
                </div>

                <div v-if="p.connector !== false">
                  <div class="text-[11px] text-gray-500 mb-1">Connector colour</div>
                  <VTextField
                    :model-value="p.connector_color ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    placeholder="grey-lighten-2"
                    class="border rounded-xl border-neutral-300 overflow-hidden"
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
                  <div class="text-[11px] text-gray-500 mb-1">Step dot colour</div>
                  <VTextField
                    :model-value="p.step_color ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    placeholder="primary"
                    class="border rounded-xl border-neutral-300 overflow-hidden"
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
                  <div class="text-[11px] text-gray-500 mb-1.5">Dot size</div>
                  <div class="flex gap-1">
                    <button
                      v-for="sz in SIZES"
                      :key="sz.value"
                      class="flex-1 py-1.5 rounded-lg border text-xs font-medium transition-colors"
                      :class="
                        (p.step_size ?? 'default') === sz.value
                          ? 'border-blue-500 bg-blue-50 text-blue-700'
                          : 'border-gray-200 text-gray-500 hover:bg-gray-50'
                      "
                      @click="update('step_size', sz.value === 'default' ? undefined : sz.value)"
                    >
                      {{ sz.label }}
                    </button>
                  </div>
                </div>

                <div>
                  <div class="text-[11px] text-gray-500 mb-1.5">Density</div>
                  <div class="flex gap-1">
                    <button
                      v-for="d in DENSITIES"
                      :key="d.value"
                      class="flex-1 py-1.5 rounded-lg border text-xs font-medium transition-colors"
                      :class="
                        (p.density ?? 'default') === d.value
                          ? 'border-blue-500 bg-blue-50 text-blue-700'
                          : 'border-gray-200 text-gray-500 hover:bg-gray-50'
                      "
                      @click="update('density', d.value === 'default' ? undefined : d.value)"
                    >
                      {{ d.label }}
                    </button>
                  </div>
                </div>

                <VDivider />

                <!-- Behaviour -->
                <div class="text-[11px] font-semibold text-gray-400 uppercase tracking-wide">
                  Behaviour
                </div>

                <div class="flex items-center justify-between py-0.5">
                  <div>
                    <span class="text-[13px] text-gray-700">Allow check-off</span>
                    <p class="text-[10px] text-gray-400">Learners can mark steps as done</p>
                  </div>
                  <VSwitch
                    :model-value="p.allow_check_off !== false"
                    density="compact"
                    hide-details
                    color="primary"
                    @update:model-value="v => update('allow_check_off', v ? undefined : false)"
                    inset
                  />
                </div>

                <template v-if="p.allow_check_off !== false">
                  <div class="flex items-center justify-between py-0.5">
                    <div>
                      <span class="text-[13px] text-gray-700">Require in order</span>
                      <p class="text-[10px] text-gray-400">
                        Lock each step until the previous is done
                      </p>
                    </div>
                    <VSwitch
                      :model-value="!!p.require_in_order"
                      density="compact"
                      hide-details
                      color="primary"
                      @update:model-value="v => update('require_in_order', v || undefined)"
                      inset
                    />
                  </div>

                  <div class="flex items-center justify-between py-0.5">
                    <div>
                      <span class="text-[13px] text-gray-700">Show progress bar</span>
                      <p class="text-[10px] text-gray-400">X of Y steps complete</p>
                    </div>
                    <VSwitch
                      :model-value="p.show_progress !== false"
                      density="compact"
                      hide-details
                      color="primary"
                      @update:model-value="v => update('show_progress', v ? undefined : false)"
                      inset
                    />
                  </div>

                  <div class="flex items-center justify-between py-0.5">
                    <div>
                      <span class="text-[13px] text-gray-700">Persist progress</span>
                      <p class="text-[10px] text-gray-400">Save to backend for logged-in users</p>
                    </div>
                    <VSwitch
                      :model-value="p.persist_progress !== false"
                      density="compact"
                      hide-details
                      color="primary"
                      @update:model-value="v => update('persist_progress', v ? undefined : false)"
                      inset
                    />
                  </div>
                </template>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- ── Steps ── -->
          <VExpansionPanel :value="1">
            <VExpansionPanelTitle>
              Steps
              <VChip size="x-small" class="ml-2" color="primary" variant="tonal">{{
                localSteps.length
              }}</VChip>
            </VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-2 pb-2">
                <VExpansionPanels v-model="expandedSteps" multiple variant="accordion">
                  <VExpansionPanel
                    v-for="(step, idx) in localSteps"
                    :key="step.id"
                    :value="idx"
                    elevation="0"
                    class="border border-gray-200 rounded-xl mb-1 overflow-hidden"
                  >
                    <VExpansionPanelTitle class="py-2 px-3 min-h-0">
                      <div class="flex items-center gap-2 flex-1 min-w-0">
                        <span class="text-[11px] font-bold text-gray-400 shrink-0">{{
                          idx + 1
                        }}</span>
                        <span class="text-[12px] text-gray-700 truncate">{{
                          step.title || 'Untitled step'
                        }}</span>
                      </div>
                    </VExpansionPanelTitle>
                    <VExpansionPanelText>
                      <div class="space-y-2.5 pb-1">
                        <!-- Title -->
                        <div>
                          <div class="text-[11px] text-gray-500 mb-1">Title</div>
                          <VTextField
                            :model-value="step.title"
                            density="compact"
                            variant="solo-inverted"
                            flat
                            hide-details
                            placeholder="Step title…"
                            class="border rounded-xl border-neutral-300 overflow-hidden"
                            @update:model-value="v => updateStepField(idx, 'title', v)"
                          />
                        </div>

                        <!-- Body -->
                        <div>
                          <div class="text-[11px] text-gray-500 mb-1">Description</div>
                          <VTextarea
                            :model-value="step.body ?? ''"
                            density="compact"
                            variant="solo-inverted"
                            flat
                            hide-details
                            rows="2"
                            auto-grow
                            placeholder="Describe this step…"
                            class="border rounded-xl border-neutral-300 overflow-hidden"
                            @update:model-value="v => updateStepField(idx, 'body', v)"
                          />
                        </div>

                        <!-- Callout type -->
                        <div>
                          <div class="text-[11px] text-gray-500 mb-1.5">Callout type</div>
                          <div class="flex gap-1">
                            <button
                              v-for="ct in CALLOUT_TYPES"
                              :key="ct.value"
                              class="flex-1 py-1 rounded-lg border text-[11px] font-medium transition-colors"
                              :class="
                                (step.callout_type ?? 'none') === ct.value
                                  ? 'border-blue-500 bg-blue-50 text-blue-700'
                                  : 'border-gray-200 text-gray-500 hover:bg-gray-50'
                              "
                              @click="updateStepField(idx, 'callout_type', ct.value)"
                            >
                              {{ ct.label }}
                            </button>
                          </div>
                        </div>

                        <!-- Callout text -->
                        <div v-if="step.callout_type && step.callout_type !== 'none'">
                          <div class="text-[11px] text-gray-500 mb-1">Callout text</div>
                          <VTextarea
                            :model-value="step.callout_text ?? ''"
                            density="compact"
                            variant="solo-inverted"
                            flat
                            hide-details
                            rows="2"
                            auto-grow
                            placeholder="Callout message…"
                            class="border rounded-xl border-neutral-300 overflow-hidden"
                            @update:model-value="v => updateStepField(idx, 'callout_text', v)"
                          />
                        </div>

                        <!-- Image -->
                        <div>
                          <div class="text-[11px] text-gray-500 mb-1">Image</div>
                          <div v-if="step.image_asset_id" class="mb-2">
                            <img
                              :src="`/media/${step.image_asset_id}`"
                              class="w-full rounded-lg object-cover border border-gray-100"
                              style="max-height: 120px"
                            />
                          </div>
                          <VBtn
                            variant="tonal"
                            color="primary"
                            size="small"
                            block
                            @click="assetPickerStepIdx = idx"
                          >
                            <AppIcon icon="image" class="text-[15px] mr-1" />
                            {{ step.image_asset_id ? 'Change image…' : 'Choose image…' }}
                          </VBtn>
                          <button
                            v-if="step.image_asset_id"
                            class="w-full mt-1 text-[11px] text-red-400 hover:text-red-600 text-center"
                            @click="updateStepField(idx, 'image_asset_id', '')"
                          >
                            Remove image
                          </button>
                        </div>

                        <!-- Image caption -->
                        <div v-if="step.image_asset_id">
                          <div class="text-[11px] text-gray-500 mb-1">Image caption</div>
                          <VTextField
                            :model-value="step.image_caption ?? ''"
                            density="compact"
                            variant="solo-inverted"
                            flat
                            hide-details
                            placeholder="Optional caption…"
                            class="border rounded-lg border-neutral-300 overflow-hidden"
                            @update:model-value="v => updateStepField(idx, 'image_caption', v)"
                          />
                        </div>

                        <!-- Step actions -->
                        <div class="flex items-center justify-between pt-1">
                          <div class="flex gap-1">
                            <VBtn
                              icon
                              size="x-small"
                              variant="text"
                              color="gray"
                              :disabled="idx === 0"
                              title="Move up"
                              @click="moveStep(idx, -1)"
                            >
                              <AppIcon icon="arrow_upward" class="text-[14px]" />
                            </VBtn>
                            <VBtn
                              icon
                              size="x-small"
                              variant="text"
                              color="gray"
                              :disabled="idx === localSteps.length - 1"
                              title="Move down"
                              @click="moveStep(idx, 1)"
                            >
                              <AppIcon icon="arrow_downward" class="text-[14px]" />
                            </VBtn>
                          </div>
                          <VBtn
                            size="x-small"
                            variant="text"
                            color="error"
                            @click="removeStep(idx)"
                          >
                            <AppIcon icon="delete" class="text-[14px] mr-0.5" />
                            Remove
                          </VBtn>
                        </div>
                      </div>
                    </VExpansionPanelText>
                  </VExpansionPanel>
                </VExpansionPanels>

                <!-- Add step -->
                <button
                  class="w-full py-2 rounded-xl border border-dashed border-gray-300 text-xs text-gray-400 hover:border-blue-400 hover:text-blue-500 transition-colors flex items-center justify-center gap-1"
                  @click="addStep"
                >
                  <AppIcon icon="add" class="text-[14px]" />
                  Add step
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
