<script setup lang="ts">
import { ref, computed, watch, nextTick } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import type { HotspotPin } from '@/types/blocks'
import { useBuilderStore } from '@/stores/builder'
import { useBuilderUIStore } from '@/stores/builderUI'
import AssetPickerDialog from '@/components/shared/AssetPickerDialog.vue'
import PanelContainerStyle from './PanelContainerStyle.vue'
import ChoiceBar from './parts/ChoiceBar.vue'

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
          <!-- Image source -->
          <VExpansionPanel :value="0">
            <VExpansionPanelTitle>Image</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-2">
                <!-- Thumbnail -->
                <div
                  v-if="p.asset_id"
                  class="relative rounded-brand overflow-hidden border border-b-border bg-b-surface"
                >
                  <img :src="`/media/${p.asset_id}`" class="w-full h-28 object-cover" alt="" />
                  <button
                    type="button"
                    class="insp-icon insp-remove absolute top-1.5 right-1.5 bg-b-card"
                    title="Clear image"
                    aria-label="Clear image"
                    @click="clearSource"
                  >
                    <AppIcon icon="close" size="16" />
                  </button>
                </div>

                <button type="button" class="btn btn-sm w-full" @click="assetPickerOpen = true">
                  <AppIcon icon="image" size="16" />{{
                    p.asset_id ? 'Change image…' : 'Choose from library…'
                  }}
                </button>

                <AssetPickerDialog
                  v-model="assetPickerOpen"
                  :types="['image']"
                  :current-value="(p.asset_id as string) ?? undefined"
                  :tutorial-id="builder.tutorialId ?? undefined"
                  :block-id="block.id"
                  @select="
                    (id, alt) => {
                      // The library's words, unless this picture has its own
                      if (alt && (!p.alt || id !== p.asset_id)) update('alt', alt)
                      update('asset_id', id)
                      update('src', '')
                    }
                  "
                />

                <div>
                  <div class="insp-label">Or external URL</div>
                  <VTextField
                    aria-label="Or external URL"
                    :model-value="(p.src as string) ?? ''"
                    density="compact"
                    hide-details
                    placeholder="https://example.com/image.jpg"
                    @update:model-value="
                      v => {
                        update('src', v)
                        if (v) update('asset_id', '')
                      }
                    "
                  />
                </div>

                <button
                  type="button"
                  class="insp-action"
                  v-if="hasSource && !p.asset_id"
                  @click="clearSource"
                >
                  Clear source
                </button>

                <div>
                  <div class="insp-label">Alt text</div>
                  <VTextField
                    aria-label="Alt text"
                    :model-value="(p.alt as string) ?? ''"
                    density="compact"
                    hide-details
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
              <div class="space-y-3">
                <div>
                  <div class="insp-label">Pin style</div>
                  <ChoiceBar
                    label="Pin style"
                    :model-value="p.pin_style ?? 'dot'"
                    :options="PIN_STYLE_OPTIONS"
                    @update:model-value="v => update('pin_style', v)"
                  />
                </div>

                <div>
                  <div class="insp-label">Tooltip position</div>
                  <ChoiceBar
                    label="Tooltip position"
                    :model-value="p.tooltip_side ?? 'auto'"
                    :options="TOOLTIP_SIDE_OPTIONS"
                    @update:model-value="v => update('tooltip_side', v)"
                  />
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- Pins list -->
          <VExpansionPanel :value="2">
            <VExpansionPanelTitle>
              Pins<span class="insp-count">{{ pinCount }}</span>
            </VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-2" ref="pinListRef">
                <VExpansionPanels v-model="expandedPins" multiple variant="accordion">
                  <VExpansionPanel
                    v-for="(pin, idx) in localPins"
                    :key="pin.id"
                    :value="idx"
                    :data-pin-idx="idx"
                    elevation="0"
                    class="border border-b-border rounded-brand mb-1 overflow-hidden"
                  >
                    <VExpansionPanelTitle class="py-2 px-3 min-h-0">
                      <div class="flex items-center gap-2 flex-1 min-w-0">
                        <!-- Color swatch -->
                        <span
                          class="w-3 h-3 rounded-full shrink-0 ring-1 ring-white"
                          :style="{ backgroundColor: pin.color || '#3b82f6' }"
                        />
                        <span class="text-[12px] font-semibold text-b-muted shrink-0">{{
                          idx + 1
                        }}</span>
                        <span class="text-[12px] text-b-ink2 truncate">{{
                          pin.label || 'Untitled pin'
                        }}</span>
                      </div>
                    </VExpansionPanelTitle>

                    <VExpansionPanelText>
                      <div class="space-y-2">
                        <div>
                          <div class="insp-label">Label</div>
                          <VTextField
                            aria-label="Label"
                            :model-value="pin.label"
                            density="compact"
                            hide-details
                            placeholder="Pin label"
                            @update:model-value="v => updatePinField(idx, 'label', v)"
                          />
                        </div>

                        <div>
                          <div class="insp-label">Description</div>
                          <VTextarea
                            aria-label="Description"
                            :model-value="pin.description ?? ''"
                            density="compact"
                            hide-details
                            rows="2"
                            auto-grow
                            placeholder="Optional description shown in tooltip"
                            @update:model-value="v => updatePinField(idx, 'description', v)"
                          />
                        </div>

                        <!-- Color swatches -->
                        <div>
                          <div class="insp-label">Color</div>
                          <div class="flex gap-1.5 flex-wrap">
                            <button
                              v-for="color in PIN_COLORS"
                              :key="color"
                              type="button"
                              :aria-label="color"
                              :aria-pressed="(pin.color || '#3b82f6') === color"
                              class="w-6 h-6 rounded-full ring-2 transition-colors"
                              :class="
                                (pin.color || '#3b82f6') === color
                                  ? 'ring-b-subtle scale-110'
                                  : 'ring-transparent hover:ring-b-border2'
                              "
                              :style="{ backgroundColor: color }"
                              @click="updatePinField(idx, 'color', color)"
                            />
                          </div>
                        </div>

                        <!-- Pin image -->
                        <div>
                          <div class="insp-label">
                            Popover image <span class="text-b-muted font-normal">(optional)</span>
                          </div>
                          <div
                            v-if="pin.image_asset_id"
                            class="relative rounded-brand overflow-hidden border border-b-border bg-b-surface mb-1"
                          >
                            <img
                              :src="`/media/${pin.image_asset_id}`"
                              class="w-full object-cover"
                              style="max-height: 80px"
                              alt=""
                            />
                            <button
                              type="button"
                              class="insp-icon insp-remove absolute top-1 right-1 bg-b-card"
                              title="Remove image"
                              aria-label="Remove image"
                              @click="updatePinField(idx, 'image_asset_id', '')"
                            >
                              <AppIcon icon="close" size="16" />
                            </button>
                          </div>
                          <button
                            type="button"
                            class="btn btn-sm w-full"
                            @click="pinAssetPickerIdx = idx"
                          >
                            <AppIcon icon="image" size="16" />{{
                              pin.image_asset_id ? 'Change image…' : 'Add image…'
                            }}
                          </button>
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
                        <div class="insp-label">
                          Position: {{ Math.round(pin.x) }}% × {{ Math.round(pin.y) }}%
                          <span class="italic">(drag on image to reposition)</span>
                        </div>

                        <!-- Actions -->
                        <div class="flex items-center justify-between pt-1">
                          <div class="flex gap-1">
                            <button
                              type="button"
                              class="insp-icon"
                              title="Move up"
                              aria-label="Move up"
                              :disabled="idx === 0"
                              @click="movePin(idx, -1)"
                            >
                              <AppIcon icon="arrow_upward" size="16" />
                            </button>
                            <button
                              type="button"
                              class="insp-icon"
                              title="Move down"
                              aria-label="Move down"
                              :disabled="idx === localPins.length - 1"
                              @click="movePin(idx, 1)"
                            >
                              <AppIcon icon="arrow_downward" size="16" />
                            </button>
                          </div>
                          <button
                            type="button"
                            class="insp-action insp-danger"
                            @click="removePin(idx)"
                          >
                            Remove
                          </button>
                        </div>
                      </div>
                    </VExpansionPanelText>
                  </VExpansionPanel>
                </VExpansionPanels>

                <!-- Add pin button -->
                <button type="button" class="add-row" @click="addPin">
                  <AppIcon icon="add" size="16" />Add pin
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
