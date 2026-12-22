<script setup lang="ts">
import { ref, computed, watch, nextTick } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import type { HotspotPin } from '@/types/blocks'
import { useBuilderStore } from '@/stores/builder'
import { useBuilderUIStore } from '@/stores/builderUI'
import AssetPickerDialog from '@/components/shared/AssetPickerDialog.vue'
import PanelContainerStyle from './PanelContainerStyle.vue'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()
const builderUI = useBuilderUIStore()

const p = computed(() => props.block.props as Record<string, any>)
function update(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

const tab = ref('component')

// ── Container tab ─────────────────────────────────────────────────────────────

const assetPickerOpen = ref(false)
const pinAssetPickerIdx = ref<number | null>(null)

// ── Local pins ─────────────────────────────────────────────────────────────────

const localPins = ref<HotspotPin[]>(JSON.parse(JSON.stringify(p.value.pins ?? [])))
const expandedPins = ref<number[]>([])

// Keep localPins in sync when builder mutates props externally (e.g. drag reposition)
watch(
  () => (props.block.props as any).pins as HotspotPin[] | undefined,
  incoming => {
    const next = incoming ?? []
    // Preserve label/description edits in progress: only sync x/y/color from external
    localPins.value = next.map(inPin => {
      const existing = localPins.value.find(lp => lp.id === inPin.id)
      return existing ? { ...existing, x: inPin.x, y: inPin.y } : { ...inPin }
    })
  },
  { deep: true },
)

function pushPins() {
  update('pins', JSON.parse(JSON.stringify(localPins.value)))
}

function addPin() {
  const pin: HotspotPin = {
    id: crypto.randomUUID(),
    x: 50,
    y: 50,
    label: 'New pin',
    description: '',
  }
  localPins.value.push(pin)
  expandedPins.value = [localPins.value.length - 1]
  pushPins()
}

function removePin(idx: number) {
  localPins.value.splice(idx, 1)
  pushPins()
}

function movePin(idx: number, dir: -1 | 1) {
  const target = idx + dir
  if (target < 0 || target >= localPins.value.length) return
  ;[localPins.value[idx], localPins.value[target]] = [localPins.value[target], localPins.value[idx]]
  pushPins()
}

function updatePinField(idx: number, key: keyof HotspotPin, value: string) {
  ;(localPins.value[idx] as any)[key] = value
  pushPins()
}

const pinCount = computed(() => localPins.value.length)

// ── Focus a pin from BuilderImageHotspot pin-click ────────────────────────────

const pinListRef = ref<HTMLElement | null>(null)

watch(
  () => builderUI.focusedPinId,
  async pinId => {
    if (!pinId) return
    const idx = localPins.value.findIndex(p => p.id === pinId)
    if (idx === -1) {
      builderUI.focusedPinId = null
      return
    }

    tab.value = 'component'
    if (!expandedPins.value.includes(idx)) expandedPins.value = [...expandedPins.value, idx]

    builderUI.focusedPinId = null

    await nextTick()
    await nextTick() // two ticks: one for tab switch, one for expansion
    const panelEl = pinListRef.value?.querySelector(`[data-pin-idx="${idx}"]`)
    panelEl?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
  },
)

// ── Image source helpers ───────────────────────────────────────────────────────

const hasSource = computed(() => !!(p.value.asset_id || p.value.src))

function clearSource() {
  update('asset_id', '')
  update('src', '')
}

// ── Pin style / tooltip options ────────────────────────────────────────────────

const PIN_STYLE_OPTIONS = [
  { value: 'dot', label: 'Dot' },
  { value: 'numbered', label: 'Numbered' },
]

const TOOLTIP_SIDE_OPTIONS = [
  { value: 'auto', label: 'Auto' },
  { value: 'top', label: 'Top' },
  { value: 'bottom', label: 'Bottom' },
]

const PIN_COLORS = [
  '#3b82f6',
  '#10b981',
  '#f59e0b',
  '#ef4444',
  '#8b5cf6',
  '#ec4899',
  '#06b6d4',
  '#84cc16',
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
        <VExpansionPanels multiple :model-value="[0, 1, 2]">
          <!-- Image source -->
          <VExpansionPanel :value="0">
            <VExpansionPanelTitle>Image</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-2 pb-2">
                <!-- Thumbnail -->
                <div
                  v-if="p.asset_id"
                  class="relative rounded-xl overflow-hidden border border-gray-200 bg-gray-50"
                >
                  <img :src="`/media/${p.asset_id}`" class="w-full h-28 object-cover" alt="" />
                  <VBtn
                    icon
                    size="x-small"
                    variant="elevated"
                    class="absolute top-1.5 right-1.5 bg-white! text-gray-500"
                    title="Clear image"
                    @click="clearSource"
                  >
                    <AppIcon icon="close" class="text-[14px]" />
                  </VBtn>
                </div>

                <VBtn
                  variant="outlined"
                  size="small"
                  class="w-full border-neutral-300 text-gray-600 justify-start"
                  @click="assetPickerOpen = true"
                >
                  <AppIcon icon="image" class="text-[16px] mr-2" />
                  {{ p.asset_id ? 'Change image…' : 'Choose from library…' }}
                </VBtn>

                <AssetPickerDialog
                  v-model="assetPickerOpen"
                  :types="['image']"
                  :current-value="(p.asset_id as string) ?? undefined"
                  :tutorial-id="builder.tutorialId ?? undefined"
                  :block-id="block.id"
                  @select="
                    id => {
                      update('asset_id', id)
                      update('src', '')
                    }
                  "
                />

                <div>
                  <div class="text-[10px] text-gray-400 mb-1">Or external URL</div>
                  <VTextField
                    :model-value="(p.src as string) ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    placeholder="https://example.com/image.jpg"
                    @update:model-value="
                      v => {
                        update('src', v)
                        if (v) update('asset_id', '')
                      }
                    "
                  />
                </div>

                <VBtn
                  v-if="hasSource && !p.asset_id"
                  variant="plain"
                  size="x-small"
                  class="text-gray-400 px-0!"
                  @click="clearSource"
                  >Clear source</VBtn
                >

                <div>
                  <div class="text-[10px] text-gray-400 mb-1">Alt text</div>
                  <VTextField
                    :model-value="(p.alt as string) ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    placeholder="Describe the image"
                    @update:model-value="v => update('alt', v)"
                  />
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- Display settings -->
          <VExpansionPanel :value="1">
            <VExpansionPanelTitle>Settings</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3 pb-2">
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Pin style</div>
                  <VBtnToggle
                    :model-value="p.pin_style ?? 'dot'"
                    mandatory
                    density="compact"
                    variant="outlined"
                    divided
                    rounded="lg"
                    class="w-full"
                    @update:model-value="v => update('pin_style', v)"
                  >
                    <VBtn
                      v-for="opt in PIN_STYLE_OPTIONS"
                      :key="opt.value"
                      :value="opt.value"
                      class="flex-1 text-xs"
                    >
                      {{ opt.label }}
                    </VBtn>
                  </VBtnToggle>
                </div>

                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Tooltip position</div>
                  <VBtnToggle
                    :model-value="p.tooltip_side ?? 'auto'"
                    mandatory
                    density="compact"
                    variant="outlined"
                    divided
                    rounded="lg"
                    class="w-full"
                    @update:model-value="v => update('tooltip_side', v)"
                  >
                    <VBtn
                      v-for="opt in TOOLTIP_SIDE_OPTIONS"
                      :key="opt.value"
                      :value="opt.value"
                      class="flex-1 text-xs"
                    >
                      {{ opt.label }}
                    </VBtn>
                  </VBtnToggle>
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- Pins list -->
          <VExpansionPanel :value="2">
            <VExpansionPanelTitle>
              Pins
              <VChip size="x-small" class="ml-2" color="primary" variant="tonal">{{
                pinCount
              }}</VChip>
            </VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-2 pb-2" ref="pinListRef">
                <VExpansionPanels v-model="expandedPins" multiple variant="accordion">
                  <VExpansionPanel
                    v-for="(pin, idx) in localPins"
                    :key="pin.id"
                    :value="idx"
                    :data-pin-idx="idx"
                    elevation="0"
                    class="border border-gray-200 rounded-xl mb-1 overflow-hidden"
                  >
                    <VExpansionPanelTitle class="py-2 px-3 min-h-0">
                      <div class="flex items-center gap-2 flex-1 min-w-0">
                        <!-- Color swatch -->
                        <span
                          class="w-3 h-3 rounded-full shrink-0 ring-1 ring-white shadow-sm"
                          :style="{ backgroundColor: pin.color || '#3b82f6' }"
                        />
                        <span class="text-[11px] font-semibold text-gray-500 shrink-0">{{
                          idx + 1
                        }}</span>
                        <span class="text-[12px] text-gray-700 truncate">{{
                          pin.label || 'Untitled pin'
                        }}</span>
                      </div>
                    </VExpansionPanelTitle>

                    <VExpansionPanelText>
                      <div class="space-y-2 pb-1">
                        <div>
                          <div class="text-[11px] text-gray-500 mb-1">Label</div>
                          <VTextField
                            :model-value="pin.label"
                            density="compact"
                            variant="solo-inverted"
                            flat
                            hide-details
                            placeholder="Pin label"
                            class="border rounded-xl border-neutral-300 overflow-hidden"
                            @update:model-value="v => updatePinField(idx, 'label', v)"
                          />
                        </div>

                        <div>
                          <div class="text-[11px] text-gray-500 mb-1">Description</div>
                          <VTextarea
                            :model-value="pin.description ?? ''"
                            density="compact"
                            variant="solo-inverted"
                            flat
                            hide-details
                            rows="2"
                            auto-grow
                            placeholder="Optional description shown in tooltip"
                            class="border rounded-xl border-neutral-300 overflow-hidden"
                            @update:model-value="v => updatePinField(idx, 'description', v)"
                          />
                        </div>

                        <!-- Color swatches -->
                        <div>
                          <div class="text-[11px] text-gray-500 mb-1">Color</div>
                          <div class="flex gap-1.5 flex-wrap">
                            <button
                              v-for="color in PIN_COLORS"
                              :key="color"
                              class="w-6 h-6 rounded-full ring-2 transition-all"
                              :class="
                                (pin.color || '#3b82f6') === color
                                  ? 'ring-gray-700 scale-110'
                                  : 'ring-transparent hover:ring-gray-300'
                              "
                              :style="{ backgroundColor: color }"
                              @click="updatePinField(idx, 'color', color)"
                            />
                          </div>
                        </div>

                        <!-- Pin image -->
                        <div>
                          <div class="text-[11px] text-gray-500 mb-1">
                            Popover image <span class="text-gray-400 font-normal">(optional)</span>
                          </div>
                          <div
                            v-if="pin.image_asset_id"
                            class="relative rounded-lg overflow-hidden border border-gray-200 bg-gray-50 mb-1"
                          >
                            <img
                              :src="`/media/${pin.image_asset_id}`"
                              class="w-full object-cover"
                              style="max-height: 80px"
                              alt=""
                            />
                            <VBtn
                              icon
                              size="x-small"
                              variant="elevated"
                              class="absolute top-1 right-1 bg-white! text-gray-500"
                              title="Remove image"
                              @click="updatePinField(idx, 'image_asset_id', '')"
                            >
                              <AppIcon icon="close" class="text-[12px]" />
                            </VBtn>
                          </div>
                          <VBtn
                            variant="outlined"
                            size="x-small"
                            class="w-full border-neutral-300 text-gray-600 justify-start"
                            @click="pinAssetPickerIdx = idx"
                          >
                            <AppIcon icon="image" class="text-[14px] mr-1.5" />
                            {{ pin.image_asset_id ? 'Change image…' : 'Add image…' }}
                          </VBtn>
                          <AssetPickerDialog
                            :model-value="pinAssetPickerIdx === idx"
                            :types="['image']"
                            :current-value="pin.image_asset_id ?? undefined"
                            :tutorial-id="builder.tutorialId ?? undefined"
                            :block-id="block.id"
                            @update:model-value="
                              v => {
                                if (!v) pinAssetPickerIdx = null
                              }
                            "
                            @select="
                              id => {
                                updatePinField(idx, 'image_asset_id', id)
                                pinAssetPickerIdx = null
                              }
                            "
                          />
                        </div>

                        <!-- Position readout -->
                        <div class="text-[10px] text-gray-400">
                          Position: {{ Math.round(pin.x) }}% × {{ Math.round(pin.y) }}%
                          <span class="italic">(drag on image to reposition)</span>
                        </div>

                        <!-- Actions -->
                        <div class="flex items-center justify-between pt-1">
                          <div class="flex gap-1">
                            <VBtn
                              icon
                              size="x-small"
                              variant="text"
                              color="gray"
                              :disabled="idx === 0"
                              title="Move up"
                              @click="movePin(idx, -1)"
                            >
                              <AppIcon icon="arrow_upward" class="text-[14px]" />
                            </VBtn>
                            <VBtn
                              icon
                              size="x-small"
                              variant="text"
                              color="gray"
                              :disabled="idx === localPins.length - 1"
                              title="Move down"
                              @click="movePin(idx, 1)"
                            >
                              <AppIcon icon="arrow_downward" class="text-[14px]" />
                            </VBtn>
                          </div>
                          <VBtn size="x-small" variant="text" color="error" @click="removePin(idx)">
                            <AppIcon icon="delete" class="text-[14px] mr-0.5" />
                            Remove
                          </VBtn>
                        </div>
                      </div>
                    </VExpansionPanelText>
                  </VExpansionPanel>
                </VExpansionPanels>

                <!-- Add pin button -->
                <button
                  class="w-full py-2 rounded-xl border border-dashed border-gray-300 text-xs text-gray-400 hover:border-blue-400 hover:text-blue-500 transition-colors flex items-center justify-center gap-1"
                  @click="addPin"
                >
                  <AppIcon icon="add" class="text-[14px]" />
                  Add pin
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
  </VSheet>
</template>
