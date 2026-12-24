<script setup lang="ts">
import { ref, computed } from 'vue'
import { useBuilderStore } from '@/stores/builder'
import type { AnyBlock, BlockStyle } from '@/types/tutorial'
import ColorAlphaPicker from '@/components/shared/ColorAlphaPicker.vue'
import AssetPickerDialog from '@/components/shared/AssetPickerDialog.vue'

const props = defineProps<{
  block: AnyBlock
  showContentLayout?: boolean
}>()

const builder = useBuilderStore()

const p = computed(() => props.block.props as Record<string, any>)

function styleVal(key: keyof BlockStyle): string {
  return (props.block.style?.[key] as string) ?? ''
}
function updateStyle(key: keyof BlockStyle, value: string) {
  builder.updateStyle(props.block.id, key, value)
}
function updateProp(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

// ── Background ─────────────────────────────────────────────────────────────

const bgType = computed(() => (p.value._bgType as string) ?? 'solid')

const bgImagePickerOpen = ref(false)
const bgVideoPickerOpen = ref(false)
const bgVideoPosterPickerOpen = ref(false)
const gradientRawOpen = ref(false)

const BORDER_STYLE_OPTIONS = [
  { label: 'Solid', value: 'solid' },
  { label: 'Dashed', value: 'dashed' },
  { label: 'Dotted', value: 'dotted' },
  { label: 'Double', value: 'double' },
  { label: 'None', value: 'none' },
]

const ANGLE_PRESETS_GRID: Array<{ angle: number } | null> = [
  { angle: 315 },
  { angle: 0 },
  { angle: 45 },
  { angle: 270 },
  null,
  { angle: 90 },
  { angle: 225 },
  { angle: 180 },
  { angle: 135 },
]

const DEFAULT_STOPS = [
  { color: '#1e1b4b', position: 0 },
  { color: '#4c1d95', position: 100 },
]

const gradientStops = computed(
  () =>
    (p.value._bgGradientStops as Array<{ color: string; position: number }> | undefined) ??
    DEFAULT_STOPS,
)

const gradientAngle = computed(() => (p.value._bgGradientAngle as number) ?? 135)

const gradientCss = computed(() => {
  const stops = gradientStops.value
  return `linear-gradient(${gradientAngle.value}deg, ${stops.map(s => `${s.color} ${s.position}%`).join(', ')})`
})

function setBgType(type: string) {
  updateProp('_bgType', type)
  if (type === 'solid') {
    updateStyle('backgroundImage', '')
  } else if (type === 'gradient') {
    if (!p.value._bgGradientStops) updateProp('_bgGradientStops', DEFAULT_STOPS)
    rebuildGradient(gradientStops.value, gradientAngle.value)
    updateStyle('backgroundColor', '')
  } else if (type === 'image') {
    updateStyle('backgroundColor', '')
  } else if (type === 'video') {
    updateStyle('backgroundColor', '')
    updateStyle('backgroundImage', '')
  }
}

function rebuildGradient(stops: Array<{ color: string; position: number }>, angle: number) {
  const css = `linear-gradient(${angle}deg, ${stops.map(s => `${s.color} ${s.position}%`).join(', ')})`
  updateStyle('backgroundImage', css)
}

function setStop(index: number, key: 'color' | 'position', value: string | number) {
  const stops = gradientStops.value.map((s, i) => (i === index ? { ...s, [key]: value } : { ...s }))
  updateProp('_bgGradientStops', stops)
  rebuildGradient(stops, gradientAngle.value)
}

function addStop() {
  const stops = gradientStops.value
  if (stops.length >= 4) return
  const mid = Math.round((stops[stops.length - 2].position + stops[stops.length - 1].position) / 2)
  const newStops = [
    ...stops.slice(0, -1),
    { color: '#ffffff', position: mid },
    stops[stops.length - 1],
  ]
  updateProp('_bgGradientStops', newStops)
  rebuildGradient(newStops, gradientAngle.value)
}

function removeStop(index: number) {
  const stops = gradientStops.value
  if (stops.length <= 2) return
  const newStops = stops.filter((_, i) => i !== index)
  updateProp('_bgGradientStops', newStops)
  rebuildGradient(newStops, gradientAngle.value)
}

function setAngle(angle: number) {
  updateProp('_bgGradientAngle', angle)
  rebuildGradient(gradientStops.value, angle)
}

// ── Layout – wrapper padding / margin (written to block.style) ─────────────

const wrapPadLinked = computed(
  () =>
    !(
      styleVal('paddingTop') ||
      styleVal('paddingRight') ||
      styleVal('paddingBottom') ||
      styleVal('paddingLeft')
    ),
)
const wrapMarLinked = computed(
  () =>
    !(
      styleVal('marginTop') ||
      styleVal('marginRight') ||
      styleVal('marginBottom') ||
      styleVal('marginLeft')
    ),
)

function unlinkWrapPad() {
  const v = styleVal('padding')
  if (v) {
    updateStyle('paddingTop', v)
    updateStyle('paddingRight', v)
    updateStyle('paddingBottom', v)
    updateStyle('paddingLeft', v)
  }
  updateStyle('padding', '')
}
function linkWrapPad() {
  const v = styleVal('paddingTop') || styleVal('padding')
  updateStyle('paddingTop', '')
  updateStyle('paddingRight', '')
  updateStyle('paddingBottom', '')
  updateStyle('paddingLeft', '')
  updateStyle('padding', v)
}
function unlinkWrapMar() {
  const v = styleVal('margin')
  if (v) {
    updateStyle('marginTop', v)
    updateStyle('marginRight', v)
    updateStyle('marginBottom', v)
    updateStyle('marginLeft', v)
  }
  updateStyle('margin', '')
}
function linkWrapMar() {
  const v = styleVal('marginTop') || styleVal('margin')
  updateStyle('marginTop', '')
  updateStyle('marginRight', '')
  updateStyle('marginBottom', '')
  updateStyle('marginLeft', '')
  updateStyle('margin', v)
}

// ── Content layout – written to block.props ────────────────────────────────

const openSections = ref(['c-bg', 'c-layout'])
</script>

<template>
  <VSheet>
    <VExpansionPanels v-model="openSections" multiple>
      <!-- ── BACKGROUND ─────────────────────────────────────────────────── -->
      <VExpansionPanel value="c-bg">
        <VExpansionPanelTitle>Background</VExpansionPanelTitle>
        <VExpansionPanelText>
          <div class="space-y-4 px-4 pb-5 pt-1">
            <!-- Type switcher -->
            <VBtnToggle
              :model-value="bgType"
              mandatory
              density="compact"
              variant="outlined"
              divided
              rounded="lg"
              class="w-full"
              @update:model-value="v => setBgType(v as string)"
            >
              <VBtn
                v-for="t in ['solid', 'gradient', 'image', 'video']"
                :key="t"
                :value="t"
                class="flex-1 capitalize"
              >
                {{ t.charAt(0).toUpperCase() + t.slice(1) }}
              </VBtn>
            </VBtnToggle>

            <!-- SOLID -->
            <template v-if="bgType === 'solid'">
              <ColorAlphaPicker
                :model-value="styleVal('backgroundColor')"
                placeholder="#ffffff"
                @update:model-value="v => updateStyle('backgroundColor', v)"
              />
              <VBtn
                variant="plain"
                size="x-small"
                class="text-gray-400 px-0!"
                @click="updateStyle('backgroundColor', 'transparent')"
                >Set transparent</VBtn
              >
            </template>

            <!-- GRADIENT -->
            <template v-else-if="bgType === 'gradient'">
              <div class="grad-preview" :style="{ background: gradientCss }" />

              <div class="grad-angle-wrap">
                <div class="grad-compass">
                  <template v-for="(preset, i) in ANGLE_PRESETS_GRID" :key="i">
                    <div v-if="preset === null" class="grad-compass-center">
                      <span class="grad-compass-val">{{ gradientAngle }}°</span>
                    </div>
                    <button
                      v-else
                      class="grad-dir-btn"
                      :class="{ 'grad-dir-btn--on': gradientAngle === preset.angle }"
                      :title="`${preset.angle}°`"
                      @click="setAngle(preset.angle)"
                    >
                      <svg
                        viewBox="0 0 16 16"
                        class="grad-arrow"
                        :style="{ transform: `rotate(${preset.angle}deg)` }"
                      >
                        <path
                          d="M8 13V3M8 3L5 6.5M8 3L11 6.5"
                          stroke="currentColor"
                          stroke-width="1.6"
                          stroke-linecap="round"
                          stroke-linejoin="round"
                          fill="none"
                        />
                      </svg>
                    </button>
                  </template>
                </div>
                <div class="grad-angle-input-wrap">
                  <VTextField
                    :model-value="String(gradientAngle)"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    type="number"
                    @update:model-value="v => setAngle(Number(v))"
                  />
                  <span class="grad-deg-unit">°</span>
                </div>
              </div>

              <div>
                <div class="flex items-center justify-between mb-2">
                  <div class="text-[11px] text-gray-500">Color stops</div>
                  <VBtn
                    v-if="gradientStops.length < 4"
                    variant="tonal"
                    size="x-small"
                    color="primary"
                    @click="addStop"
                    >+ Add stop</VBtn
                  >
                </div>

                <div class="grad-bar" :style="{ background: gradientCss }">
                  <div
                    v-for="(stop, i) in gradientStops"
                    :key="i"
                    class="grad-pip"
                    :style="{ left: stop.position + '%', backgroundColor: stop.color }"
                  />
                </div>

                <div class="grad-stop-list">
                  <div v-for="(stop, i) in gradientStops" :key="i" class="grad-stop-card">
                    <div class="grad-swatch">
                      <div class="grad-swatch-color" :style="{ backgroundColor: stop.color }" />
                      <input
                        type="color"
                        :value="stop.color"
                        class="grad-swatch-picker"
                        @input="setStop(i, 'color', ($event.target as HTMLInputElement).value)"
                      />
                    </div>
                    <VTextField
                      :model-value="stop.color"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      class="grad-hex border rounded-xl border-neutral-300 overflow-hidden"
                      placeholder="#000000"
                      @update:model-value="v => setStop(i, 'color', v ?? '')"
                    />
                    <div class="grad-pos">
                      <VSlider
                        :model-value="stop.position"
                        :min="0"
                        :max="100"
                        :step="1"
                        hide-details
                        density="compact"
                        color="primary"
                        @update:model-value="v => setStop(i, 'position', Number(v))"
                      />
                      <span class="grad-pos-val">{{ stop.position }}%</span>
                    </div>
                    <VBtn
                      v-if="gradientStops.length > 2"
                      variant="plain"
                      size="x-small"
                      icon
                      @click="removeStop(i)"
                    >
                      <AppIcon icon="close" class="text-[13px]" />
                    </VBtn>
                  </div>
                </div>
              </div>

              <div>
                <VBtn
                  variant="plain"
                  size="x-small"
                  class="text-gray-500 px-0!"
                  @click="gradientRawOpen = !gradientRawOpen"
                >
                  <span class="mr-1">{{ gradientRawOpen ? '▾' : '▸' }}</span>Raw CSS
                </VBtn>
                <VTextField
                  v-if="gradientRawOpen"
                  :model-value="styleVal('backgroundImage')"
                  density="compact"
                  variant="solo-inverted"
                  flat
                  hide-details
                  class="border rounded-xl border-neutral-300 overflow-hidden mt-1"
                  placeholder="linear-gradient(135deg, #1e1b4b, #4c1d95)"
                  @update:model-value="v => updateStyle('backgroundImage', v ?? '')"
                />
              </div>
            </template>

            <!-- IMAGE -->
            <template v-else-if="bgType === 'image'">
              <div v-if="p._bgImage" class="bg-img-thumb">
                <img :src="p._bgImage as string" />
                <div class="bg-img-thumb-overlay">
                  <button class="side-thumb-change" @click="bgImagePickerOpen = true">
                    Change
                  </button>
                  <button class="side-thumb-remove" @click="updateProp('_bgImage', '')">
                    Remove
                  </button>
                </div>
              </div>
              <button v-else class="pick-img-btn" @click="bgImagePickerOpen = true">
                <AppIcon icon="photo_library" class="text-[16px]" />
                Choose from library
              </button>

              <div>
                <div class="text-[11px] text-gray-500 mb-1">Or enter URL</div>
                <VTextField
                  :model-value="(p._bgImage as string) ?? ''"
                  density="compact"
                  variant="solo-inverted"
                  flat
                  hide-details
                  class="border rounded-xl border-neutral-300 overflow-hidden"
                  placeholder="https://…"
                  @update:model-value="
                    v => {
                      updateProp('_bgImage', v)
                      updateStyle('backgroundImage', v ? `url('${v}')` : '')
                    }
                  "
                />
              </div>

              <AssetPickerDialog
                v-model="bgImagePickerOpen"
                :types="['image']"
                :current-value="
                  (p._bgImage as string)?.startsWith('/media/')
                    ? (p._bgImage as string).replace('/media/', '')
                    : undefined
                "
                :tutorial-id="builder.tutorialId ?? undefined"
                :block-id="block.id"
                @select="
                  id => {
                    updateProp('_bgImage', `/media/${id}`)
                    updateStyle('backgroundImage', `url('/media/${id}')`)
                    updateStyle('backgroundSize', 'cover')
                    updateStyle('backgroundPosition', 'center')
                  }
                "
              />

              <div>
                <div class="text-[11px] text-gray-500 mb-1">Image fit</div>
                <VBtnToggle
                  :model-value="(p._bgFit as string) ?? 'cover'"
                  mandatory
                  density="compact"
                  variant="outlined"
                  divided
                  rounded="lg"
                  class="w-full"
                  @update:model-value="
                    v => {
                      updateProp('_bgFit', v)
                      updateStyle('backgroundSize', v as string)
                    }
                  "
                >
                  <VBtn
                    v-for="fit in ['cover', 'contain', 'auto']"
                    :key="fit"
                    :value="fit"
                    class="flex-1 capitalize"
                    >{{ fit }}</VBtn
                  >
                </VBtnToggle>
              </div>

              <div>
                <div class="text-[11px] text-gray-500 mb-1">Overlay color</div>
                <ColorAlphaPicker
                  :model-value="(p._overlayColor as string) ?? ''"
                  placeholder="#000000"
                  @update:model-value="v => updateProp('_overlayColor', v)"
                />
              </div>
              <div>
                <div class="text-[11px] text-gray-500 mb-1">Overlay opacity</div>
                <div class="flex items-center gap-3">
                  <VSlider
                    :model-value="((p._overlayOpacity as number) ?? 0.4) * 100"
                    :min="0"
                    :max="100"
                    :step="5"
                    hide-details
                    density="compact"
                    color="primary"
                    class="flex-1"
                    @update:model-value="v => updateProp('_overlayOpacity', (v as number) / 100)"
                  />
                  <span class="text-xs font-mono text-gray-600 w-8 text-right"
                    >{{ Math.round(((p._overlayOpacity as number) ?? 0.4) * 100) }}%</span
                  >
                </div>
              </div>
            </template>

            <!-- VIDEO -->
            <template v-else-if="bgType === 'video'">
              <div>
                <div class="text-[11px] text-gray-500 mb-1">Video file</div>
                <div v-if="p._bgVideoAssetId" class="bg-img-thumb">
                  <video
                    class="w-full h-full object-cover"
                    :src="`/media/${p._bgVideoAssetId as string}`"
                    muted
                    preload="metadata"
                  />
                  <div class="bg-img-thumb-overlay">
                    <button class="side-thumb-change" @click="bgVideoPickerOpen = true">
                      Change
                    </button>
                    <button class="side-thumb-remove" @click="updateProp('_bgVideoAssetId', '')">
                      Remove
                    </button>
                  </div>
                </div>
                <button v-else class="pick-img-btn" @click="bgVideoPickerOpen = true">
                  <AppIcon icon="video_library" class="text-[16px]" />
                  Choose from library
                </button>
                <AssetPickerDialog
                  v-model="bgVideoPickerOpen"
                  :types="['video']"
                  :current-value="(p._bgVideoAssetId as string) ?? undefined"
                  :tutorial-id="builder.tutorialId ?? undefined"
                  :block-id="block.id"
                  @select="id => updateProp('_bgVideoAssetId', id)"
                />
              </div>

              <div>
                <div class="text-[11px] text-gray-500 mb-1">Poster image (mobile fallback)</div>
                <div v-if="p._bgVideoPosterAssetId" class="bg-img-thumb">
                  <img :src="`/media/${p._bgVideoPosterAssetId as string}`" />
                  <div class="bg-img-thumb-overlay">
                    <button class="side-thumb-change" @click="bgVideoPosterPickerOpen = true">
                      Change
                    </button>
                    <button
                      class="side-thumb-remove"
                      @click="updateProp('_bgVideoPosterAssetId', undefined)"
                    >
                      Remove
                    </button>
                  </div>
                </div>
                <button v-else class="pick-img-btn" @click="bgVideoPosterPickerOpen = true">
                  <AppIcon icon="photo_library" class="text-[16px]" />
                  Choose from library
                </button>
                <AssetPickerDialog
                  v-model="bgVideoPosterPickerOpen"
                  :types="['image']"
                  :current-value="(p._bgVideoPosterAssetId as string) ?? undefined"
                  :tutorial-id="builder.tutorialId ?? undefined"
                  :block-id="block.id"
                  @select="id => updateProp('_bgVideoPosterAssetId', id)"
                />
              </div>

              <div class="space-y-3">
                <div class="flex items-center justify-between">
                  <div class="text-[11px] text-gray-500">Autoplay</div>
                  <VSwitch
                    :model-value="(p._bgVideoAutoplay as boolean) !== false"
                    density="compact"
                    color="primary"
                    inset
                    hide-details
                    @update:model-value="v => updateProp('_bgVideoAutoplay', v)"
                  />
                </div>
                <div class="flex items-center justify-between">
                  <div class="text-[11px] text-gray-500">Muted</div>
                  <VSwitch
                    :model-value="(p._bgVideoMuted as boolean) !== false"
                    density="compact"
                    color="primary"
                    inset
                    hide-details
                    @update:model-value="v => updateProp('_bgVideoMuted', v)"
                  />
                </div>
                <div class="flex items-center justify-between">
                  <div class="text-[11px] text-gray-500">Loop</div>
                  <VSwitch
                    :model-value="(p._bgVideoLoop as boolean) !== false"
                    density="compact"
                    color="primary"
                    inset
                    hide-details
                    @update:model-value="v => updateProp('_bgVideoLoop', v)"
                  />
                </div>
              </div>

              <div>
                <div class="text-[11px] text-gray-500 mb-1">Overlay color</div>
                <ColorAlphaPicker
                  :model-value="(p._overlayColor as string) ?? ''"
                  placeholder="#000000"
                  @update:model-value="v => updateProp('_overlayColor', v)"
                />
              </div>
              <div>
                <div class="text-[11px] text-gray-500 mb-1">Overlay opacity</div>
                <div class="flex items-center gap-3">
                  <VSlider
                    :model-value="((p._overlayOpacity as number) ?? 0.4) * 100"
                    :min="0"
                    :max="100"
                    :step="5"
                    hide-details
                    density="compact"
                    color="primary"
                    class="flex-1"
                    @update:model-value="v => updateProp('_overlayOpacity', (v as number) / 100)"
                  />
                  <span class="text-xs font-mono text-gray-600 w-8 text-right"
                    >{{ Math.round(((p._overlayOpacity as number) ?? 0.4) * 100) }}%</span
                  >
                </div>
              </div>
            </template>
          </div>
        </VExpansionPanelText>
      </VExpansionPanel>

      <!-- ── LAYOUT ──────────────────────────────────────────────────────── -->
      <VExpansionPanel value="c-layout">
        <VExpansionPanelTitle>Layout</VExpansionPanelTitle>
        <VExpansionPanelText>
          <div class="space-y-4 px-4 pb-5 pt-1">
            <div class="grid grid-cols-2 gap-3">
              <div>
                <div class="text-[11px] text-gray-500 mb-1">Width</div>
                <VTextField
                  :model-value="styleVal('width')"
                  density="compact"
                  variant="solo-inverted"
                  flat
                  hide-details
                  class="border rounded-xl border-neutral-300 overflow-hidden"
                  placeholder="100%"
                  @update:model-value="v => updateStyle('width', v ?? '')"
                />
              </div>
              <div>
                <div class="text-[11px] text-gray-500 mb-1">Height</div>
                <VTextField
                  :model-value="styleVal('height')"
                  density="compact"
                  variant="solo-inverted"
                  flat
                  hide-details
                  class="border rounded-xl border-neutral-300 overflow-hidden"
                  placeholder="auto"
                  @update:model-value="v => updateStyle('height', v ?? '')"
                />
              </div>
            </div>

            <div>
              <div class="text-[11px] text-gray-500 mb-1">Min height</div>
              <VTextField
                :model-value="styleVal('minHeight')"
                density="compact"
                variant="solo-inverted"
                flat
                hide-details
                class="border rounded-xl border-neutral-300 overflow-hidden"
                placeholder="auto"
                @update:model-value="v => updateStyle('minHeight', v ?? '')"
              />
            </div>

            <!-- Border -->
            <div class="space-y-3">
              <div
                class="text-[10px] font-bold text-gray-400 uppercase tracking-widest pt-1 border-t border-gray-100"
              >
                Border
              </div>
              <div class="grid grid-cols-2 gap-3">
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Width</div>
                  <VTextField
                    :model-value="styleVal('borderWidth')"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    placeholder="0px"
                    @update:model-value="v => updateStyle('borderWidth', v ?? '')"
                  />
                </div>
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Style</div>
                  <VSelect
                    :model-value="styleVal('borderStyle') || 'solid'"
                    :items="BORDER_STYLE_OPTIONS"
                    item-title="label"
                    item-value="value"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => updateStyle('borderStyle', v ?? '')"
                  />
                </div>
                <div class="col-span-2">
                  <div class="text-[11px] text-gray-500 mb-1">Color</div>
                  <ColorAlphaPicker
                    :model-value="styleVal('borderColor')"
                    placeholder="#000000"
                    @update:model-value="v => updateStyle('borderColor', v)"
                  />
                </div>
                <div class="col-span-2">
                  <div class="text-[11px] text-gray-500 mb-1">Border radius</div>
                  <VTextField
                    :model-value="styleVal('borderRadius')"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    placeholder="0px"
                    @update:model-value="v => updateStyle('borderRadius', v ?? '')"
                  />
                </div>
              </div>
            </div>

            <!-- Padding -->
            <div class="space-y-2">
              <div class="flex items-center justify-between">
                <div class="text-[10px] font-bold text-gray-400 uppercase tracking-widest">
                  Padding
                </div>
                <VBtn
                  variant="plain"
                  size="x-small"
                  :color="wrapPadLinked ? 'primary' : undefined"
                  @click="wrapPadLinked ? unlinkWrapPad() : linkWrapPad()"
                  >{{ wrapPadLinked ? 'All' : 'Individual' }}</VBtn
                >
              </div>
              <VTextField
                v-if="wrapPadLinked"
                :model-value="styleVal('padding')"
                density="compact"
                variant="solo-inverted"
                flat
                hide-details
                class="border rounded-xl border-neutral-300 overflow-hidden"
                placeholder="0px"
                @update:model-value="v => updateStyle('padding', v ?? '')"
              />
              <div v-else class="grid grid-cols-2 gap-2">
                <div>
                  <div class="text-[10px] text-gray-500 mb-0.5">Top</div>
                  <VTextField
                    :model-value="styleVal('paddingTop')"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    placeholder="0px"
                    @update:model-value="v => updateStyle('paddingTop', v ?? '')"
                  />
                </div>
                <div>
                  <div class="text-[10px] text-gray-500 mb-0.5">Right</div>
                  <VTextField
                    :model-value="styleVal('paddingRight')"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    placeholder="0px"
                    @update:model-value="v => updateStyle('paddingRight', v ?? '')"
                  />
                </div>
                <div>
                  <div class="text-[10px] text-gray-500 mb-0.5">Bottom</div>
                  <VTextField
                    :model-value="styleVal('paddingBottom')"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    placeholder="0px"
                    @update:model-value="v => updateStyle('paddingBottom', v ?? '')"
                  />
                </div>
                <div>
                  <div class="text-[10px] text-gray-500 mb-0.5">Left</div>
                  <VTextField
                    :model-value="styleVal('paddingLeft')"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    placeholder="0px"
                    @update:model-value="v => updateStyle('paddingLeft', v ?? '')"
                  />
                </div>
              </div>
            </div>

            <!-- Margin -->
            <div class="space-y-2">
              <div class="flex items-center justify-between">
                <div class="text-[10px] font-bold text-gray-400 uppercase tracking-widest">
                  Margin
                </div>
                <VBtn
                  variant="plain"
                  size="x-small"
                  :color="wrapMarLinked ? 'primary' : undefined"
                  @click="wrapMarLinked ? unlinkWrapMar() : linkWrapMar()"
                  >{{ wrapMarLinked ? 'All' : 'Individual' }}</VBtn
                >
              </div>
              <VTextField
                v-if="wrapMarLinked"
                :model-value="styleVal('margin')"
                density="compact"
                variant="solo-inverted"
                flat
                hide-details
                class="border rounded-xl border-neutral-300 overflow-hidden"
                placeholder="0px"
                @update:model-value="v => updateStyle('margin', v ?? '')"
              />
              <div v-else class="grid grid-cols-2 gap-2">
                <div>
                  <div class="text-[10px] text-gray-500 mb-0.5">Top</div>
                  <VTextField
                    :model-value="styleVal('marginTop')"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    placeholder="0px"
                    @update:model-value="v => updateStyle('marginTop', v ?? '')"
                  />
                </div>
                <div>
                  <div class="text-[10px] text-gray-500 mb-0.5">Right</div>
                  <VTextField
                    :model-value="styleVal('marginRight')"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    placeholder="0px"
                    @update:model-value="v => updateStyle('marginRight', v ?? '')"
                  />
                </div>
                <div>
                  <div class="text-[10px] text-gray-500 mb-0.5">Bottom</div>
                  <VTextField
                    :model-value="styleVal('marginBottom')"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    placeholder="0px"
                    @update:model-value="v => updateStyle('marginBottom', v ?? '')"
                  />
                </div>
                <div>
                  <div class="text-[10px] text-gray-500 mb-0.5">Left</div>
                  <VTextField
                    :model-value="styleVal('marginLeft')"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    placeholder="0px"
                    @update:model-value="v => updateStyle('marginLeft', v ?? '')"
                  />
                </div>
              </div>
            </div>
          </div>
        </VExpansionPanelText>
      </VExpansionPanel>

      <!-- ── CONTENT LAYOUT ────────────────────────────────────────────── -->
      <VExpansionPanel v-if="showContentLayout" value="c-flex">
        <VExpansionPanelTitle>Content Layout</VExpansionPanelTitle>
        <VExpansionPanelText>
          <div class="space-y-3 px-4 pb-4 pt-1">
            <div class="flex flex-col gap-1">
              <div class="text-[11px] text-gray-500 mb-1">Justify content</div>
              <VBtnToggle
                :model-value="(p._justifyContent as string) || 'flex-start'"
                mandatory
                variant="outlined"
                divided
                rounded="lg"
                class="w-full"
                style="flex-wrap: wrap"
                @update:model-value="v => updateProp('_justifyContent', v)"
              >
                <VBtn
                  v-for="j in ['flex-start', 'center', 'flex-end']"
                  :key="j"
                  :value="j"
                  density="compact"
                >
                  {{ j === 'flex-start' ? 'start' : j === 'flex-end' ? 'end' : j }}
                </VBtn>
              </VBtnToggle>
              <VBtnToggle
                :model-value="(p._justifyContent as string) || 'flex-start'"
                mandatory
                variant="outlined"
                divided
                rounded="lg"
                class="w-full"
                style="flex-wrap: wrap"
                @update:model-value="v => updateProp('_justifyContent', v)"
              >
                <VBtn
                  v-for="j in ['space-between', 'space-around', 'space-evenly']"
                  :key="j"
                  :value="j"
                  density="compact"
                >
                  {{
                    j === 'space-between' ? 'between' : j === 'space-around' ? 'around' : 'evenly'
                  }}
                </VBtn>
              </VBtnToggle>
            </div>

            <div class="flex flex-col gap-1">
              <div class="text-[11px] text-gray-500 mb-1">Align items</div>
              <VBtnToggle
                :model-value="(p._alignItems as string) || 'flex-start'"
                mandatory
                density="compact"
                variant="outlined"
                divided
                rounded="lg"
                class="w-full"
                @update:model-value="v => updateProp('_alignItems', v)"
              >
                <VBtn
                  v-for="a in ['flex-start', 'center']"
                  :key="a"
                  :value="a"
                  class="text-[9px]!"
                  style="width: 33.33%; flex: 0 0 33.33%"
                >
                  {{ a === 'flex-start' ? 'start' : a }}
                </VBtn>
              </VBtnToggle>
              <VBtnToggle
                :model-value="(p._alignItems as string) || 'flex-start'"
                mandatory
                density="compact"
                variant="outlined"
                divided
                rounded="lg"
                class="w-full"
                @update:model-value="v => updateProp('_alignItems', v)"
              >
                <VBtn
                  v-for="a in ['flex-end', 'stretch', 'baseline']"
                  :key="a"
                  :value="a"
                  class="text-[9px]!"
                  style="width: 33.33%; flex: 0 0 33.33%"
                >
                  {{ a === 'flex-end' ? 'end' : a }}
                </VBtn>
              </VBtnToggle>
            </div>

            <div>
              <div class="text-[11px] text-gray-500 mb-1">Wrap</div>
              <VBtnToggle
                :model-value="(p._flexWrap as string) || 'nowrap'"
                mandatory
                density="compact"
                variant="outlined"
                divided
                rounded="lg"
                class="w-full"
                @update:model-value="v => updateProp('_flexWrap', v)"
              >
                <VBtn
                  v-for="w in ['nowrap', 'wrap', 'wrap-reverse']"
                  :key="w"
                  :value="w"
                  class="flex-1 text-[9px]!"
                  >{{ w }}</VBtn
                >
              </VBtnToggle>
            </div>

            <div>
              <div class="text-[11px] text-gray-500 mb-1">Gap</div>
              <VTextField
                :model-value="(p._gap as string) ?? ''"
                density="compact"
                variant="solo-inverted"
                flat
                hide-details
                class="border rounded-xl border-neutral-300 overflow-hidden"
                placeholder="0.75rem"
                @update:model-value="v => updateProp('_gap', v ?? '')"
              />
            </div>
          </div>
        </VExpansionPanelText>
      </VExpansionPanel>
    </VExpansionPanels>
  </VSheet>
</template>

<style scoped>
/* Gradient preview */
.grad-preview {
  height: 48px;
  border-radius: var(--brand-radius);
  border: 1px solid #e5e7eb;
}

.grad-angle-wrap {
  display: flex;
  align-items: center;
  gap: 12px;
}

.grad-compass {
  display: grid;
  grid-template-columns: repeat(3, 28px);
  grid-template-rows: repeat(3, 28px);
  gap: 2px;
  flex-shrink: 0;
}

.grad-compass-center {
  display: flex;
  align-items: center;
  justify-content: center;
}

.grad-compass-val {
  font-size: 9px;
  font-weight: 600;
  color: #6b7280;
}

.grad-dir-btn {
  width: 28px;
  height: 28px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1px solid #e5e7eb;
  border-radius: var(--brand-radius);
  background: #f9fafb;
  cursor: pointer;
  color: #9ca3af;
  transition: all 0.12s;
}
.grad-dir-btn:hover {
  background: #f3f4f6;
  color: #374151;
}
.grad-dir-btn--on {
  background: #dbeafe;
  border-color: #93c5fd;
  color: #2563eb;
}

.grad-arrow {
  width: 12px;
  height: 12px;
}

.grad-angle-input-wrap {
  display: flex;
  align-items: center;
  gap: 4px;
  flex: 1;
}

.grad-deg-unit {
  font-size: 12px;
  color: #6b7280;
}

.grad-bar {
  height: 12px;
  border-radius: var(--brand-radius);
  position: relative;
  margin-bottom: 12px;
}

.grad-pip {
  position: absolute;
  top: 50%;
  transform: translate(-50%, -50%);
  width: 12px;
  height: 12px;
  border-radius: 50%;
  border: 2px solid white;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.2);
}

.grad-stop-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.grad-stop-card {
  display: flex;
  align-items: center;
  gap: 6px;
}

.grad-swatch {
  position: relative;
  width: 28px;
  height: 28px;
  border-radius: var(--brand-radius);
  border: 1px solid #e5e7eb;
  overflow: hidden;
  cursor: pointer;
  flex-shrink: 0;
}

.grad-swatch-color {
  width: 100%;
  height: 100%;
}

.grad-swatch-picker {
  position: absolute;
  inset: 0;
  opacity: 0;
  cursor: pointer;
  width: 100%;
  height: 100%;
}

.grad-hex {
  flex: 1;
  min-width: 0;
}

.grad-pos {
  display: flex;
  align-items: center;
  gap: 4px;
  width: 100px;
  flex-shrink: 0;
}

.grad-pos-val {
  font-size: 10px;
  color: #6b7280;
  width: 28px;
  text-align: right;
  flex-shrink: 0;
}

/* Image/video thumbnail */
.bg-img-thumb {
  position: relative;
  width: 100%;
  height: 80px;
  border-radius: var(--brand-radius);
  overflow: hidden;
  border: 1px solid #e5e7eb;
}
.bg-img-thumb img,
.bg-img-thumb video {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.bg-img-thumb-overlay {
  position: absolute;
  inset: 0;
  background: rgba(0, 0, 0, 0.4);
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  opacity: 0;
  transition: opacity 0.15s;
}
.bg-img-thumb:hover .bg-img-thumb-overlay {
  opacity: 1;
}

.side-thumb-change,
.side-thumb-remove {
  font-size: 11px;
  font-weight: 600;
  padding: 4px 10px;
  border-radius: var(--brand-radius);
  border: none;
  cursor: pointer;
  color: white;
}
.side-thumb-change {
  background: rgba(255, 255, 255, 0.2);
}
.side-thumb-change:hover {
  background: rgba(255, 255, 255, 0.35);
}
.side-thumb-remove {
  background: rgba(239, 68, 68, 0.7);
}
.side-thumb-remove:hover {
  background: rgba(239, 68, 68, 0.9);
}

.pick-img-btn {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 12px;
  border: 1.5px dashed #d1d5db;
  border-radius: var(--brand-radius);
  background: #f9fafb;
  color: #6b7280;
  font-size: 12px;
  cursor: pointer;
  transition: all 0.12s;
}
.pick-img-btn:hover {
  background: #f3f4f6;
  border-color: #9ca3af;
  color: #374151;
}
</style>
