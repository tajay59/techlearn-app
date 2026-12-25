<script setup lang="ts">
// The box around a block: its background, size, border and space. The Container
// tab of every block but the hero, which keeps its own.
import { computed, ref } from 'vue'
import { useBuilderStore } from '@/stores/builder'
import type { AnyBlock, BlockStyle } from '@/types/tutorial'
import ColorAlphaPicker from '@/components/shared/ColorAlphaPicker.vue'
import BackgroundType from './parts/BackgroundType.vue'
import BorderFields from './parts/BorderFields.vue'
import ContentLayoutFields from './parts/ContentLayoutFields.vue'
import GradientFields, { type GradientStop } from './parts/GradientFields.vue'
import OverlayFields from './parts/OverlayFields.vue'
import PickedMedia from './parts/PickedMedia.vue'
import SidesFields, { type Side } from './parts/SidesFields.vue'
import VideoFields from './parts/VideoFields.vue'

const props = defineProps<{ block: AnyBlock; showContentLayout?: boolean }>()

const builder = useBuilderStore()
const p = computed(() => props.block.props as Record<string, any>)

const styleVal = (key: keyof BlockStyle) => (props.block.style?.[key] as string) ?? ''
function updateStyle(key: keyof BlockStyle, value: string | null) {
  builder.updateStyle(props.block.id, key, value ?? '')
}
function updateProp(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

const openSections = ref(['c-bg', 'c-layout'])

// ── Background ─────────────────────────────────────────────────────────────

const DEFAULT_STOPS: GradientStop[] = [
  { color: '#1e1b4b', position: 0 },
  { color: '#4c1d95', position: 100 },
]
const bgType = computed(() => (p.value._bgType as string) ?? 'solid')
const stops = computed(
  () => (p.value._bgGradientStops as GradientStop[] | undefined) ?? DEFAULT_STOPS,
)
const angle = computed(() => (p.value._bgGradientAngle as number) ?? 135)

/** The block shows its style; the stops and the angle are kept to edit it again. */
function writeGradient(to: GradientStop[], deg: number) {
  updateStyle(
    'backgroundImage',
    `linear-gradient(${deg}deg, ${to.map(s => `${s.color} ${s.position}%`).join(', ')})`,
  )
}
function setBgType(type: string) {
  updateProp('_bgType', type)
  if (type === 'solid') {
    updateStyle('backgroundImage', '')
  } else if (type === 'gradient') {
    if (!p.value._bgGradientStops) updateProp('_bgGradientStops', DEFAULT_STOPS)
    writeGradient(stops.value, angle.value)
    updateStyle('backgroundColor', '')
  } else if (type === 'image') {
    updateStyle('backgroundColor', '')
  } else if (type === 'video') {
    updateStyle('backgroundColor', '')
    updateStyle('backgroundImage', '')
  }
}
function setStops(value: GradientStop[]) {
  updateProp('_bgGradientStops', value)
  writeGradient(value, angle.value)
}
function setAngle(value: number) {
  updateProp('_bgGradientAngle', value)
  writeGradient(stops.value, value)
}

function pickImage(id: string) {
  updateProp('_bgImage', `/media/${id}`)
  updateStyle('backgroundImage', `url('/media/${id}')`)
  updateStyle('backgroundSize', 'cover')
  updateStyle('backgroundPosition', 'center')
}
function typeImage(address: string) {
  updateProp('_bgImage', address)
  updateStyle('backgroundImage', address ? `url('${address}')` : '')
}
function setFit(fit: string) {
  updateProp('_bgFit', fit)
  updateStyle('backgroundSize', fit)
}

// ── Layout ─────────────────────────────────────────────────────────────────

const BORDER = {
  width: 'borderWidth',
  style: 'borderStyle',
  color: 'borderColor',
  radius: 'borderRadius',
} as const
const FLEX = {
  justify: '_justifyContent',
  align: '_alignItems',
  wrap: '_flexWrap',
  gap: '_gap',
} as const
const SIZES = [
  { key: 'width', label: 'Width', placeholder: '100%' },
  { key: 'height', label: 'Height', placeholder: 'auto' },
] as const
const sideKey = (name: 'padding' | 'margin', side: Side) =>
  (side === 'all' ? name : name + side[0].toUpperCase() + side.slice(1)) as keyof BlockStyle
</script>

<template>
  <VExpansionPanels v-model="openSections" multiple>
    <VExpansionPanel value="c-bg">
      <VExpansionPanelTitle>Background</VExpansionPanelTitle>
      <VExpansionPanelText>
        <div class="space-y-4">
          <BackgroundType :type="bgType" @change="setBgType" />

          <div v-if="bgType === 'solid'">
            <ColorAlphaPicker
              :model-value="styleVal('backgroundColor')"
              label="Background"
              placeholder="#ffffff"
              @update:model-value="v => updateStyle('backgroundColor', v)"
            />
            <button
              type="button"
              class="insp-action mt-2"
              @click="updateStyle('backgroundColor', 'transparent')"
            >
              Set transparent
            </button>
          </div>

          <GradientFields
            v-else-if="bgType === 'gradient'"
            :stops="stops"
            :angle="angle"
            :raw="styleVal('backgroundImage')"
            @stops="setStops"
            @angle="setAngle"
            @raw="v => updateStyle('backgroundImage', v)"
          />

          <template v-else-if="bgType === 'image'">
            <PickedMedia
              :block-id="block.id"
              :src="p._bgImage ?? ''"
              :current="
                p._bgImage?.startsWith('/media/') ? p._bgImage.replace('/media/', '') : undefined
              "
              @select="pickImage"
              @remove="updateProp('_bgImage', '')"
            />
            <div>
              <div class="insp-label">Or enter URL</div>
              <VTextField
                :model-value="p._bgImage ?? ''"
                placeholder="https://…"
                aria-label="Image URL"
                @update:model-value="typeImage"
              />
            </div>
            <div role="group" aria-label="Image fit">
              <div class="insp-label">Image fit</div>
              <div class="insp-toggle">
                <button
                  v-for="fit in ['cover', 'contain', 'auto']"
                  :key="fit"
                  type="button"
                  class="capitalize"
                  :aria-pressed="(p._bgFit ?? 'cover') === fit"
                  @click="setFit(fit)"
                >
                  {{ fit }}
                </button>
              </div>
            </div>
          </template>

          <VideoFields
            v-else-if="bgType === 'video'"
            :block-id="block.id"
            :video="p._bgVideoAssetId"
            :poster="p._bgVideoPosterAssetId"
            :autoplay="p._bgVideoAutoplay !== false"
            :muted="p._bgVideoMuted !== false"
            :loop="p._bgVideoLoop !== false"
            @video="id => updateProp('_bgVideoAssetId', id)"
            @poster="id => updateProp('_bgVideoPosterAssetId', id)"
            @autoplay="v => updateProp('_bgVideoAutoplay', v)"
            @muted="v => updateProp('_bgVideoMuted', v)"
            @loop="v => updateProp('_bgVideoLoop', v)"
          />

          <OverlayFields
            v-if="bgType === 'image' || bgType === 'video'"
            :color="p._overlayColor ?? ''"
            :opacity="p._overlayOpacity ?? 0.4"
            @color="v => updateProp('_overlayColor', v)"
            @opacity="v => updateProp('_overlayOpacity', v)"
          />
        </div>
      </VExpansionPanelText>
    </VExpansionPanel>

    <VExpansionPanel value="c-layout">
      <VExpansionPanelTitle>Layout</VExpansionPanelTitle>
      <VExpansionPanelText>
        <div class="space-y-4">
          <div class="grid grid-cols-2 gap-3">
            <div v-for="f in SIZES" :key="f.key">
              <div class="insp-label">{{ f.label }}</div>
              <VTextField
                :model-value="styleVal(f.key)"
                :placeholder="f.placeholder"
                :aria-label="f.label"
                @update:model-value="v => updateStyle(f.key, v)"
              />
            </div>
          </div>
          <div>
            <div class="insp-label">Min height</div>
            <VTextField
              :model-value="styleVal('minHeight')"
              placeholder="auto"
              aria-label="Min height"
              @update:model-value="v => updateStyle('minHeight', v)"
            />
          </div>
          <BorderFields
            class="insp-part"
            :value="part => styleVal(BORDER[part])"
            :set="(part, v) => updateStyle(BORDER[part], v)"
          />
          <SidesFields
            class="insp-part"
            label="Padding"
            :value="side => styleVal(sideKey('padding', side))"
            :set="(side, v) => updateStyle(sideKey('padding', side), v)"
          />
          <SidesFields
            class="insp-part"
            label="Margin"
            :value="side => styleVal(sideKey('margin', side))"
            :set="(side, v) => updateStyle(sideKey('margin', side), v)"
          />
        </div>
      </VExpansionPanelText>
    </VExpansionPanel>

    <VExpansionPanel v-if="showContentLayout" value="c-flex">
      <VExpansionPanelTitle>Content Layout</VExpansionPanelTitle>
      <VExpansionPanelText>
        <ContentLayoutFields
          :value="part => p[FLEX[part]] ?? ''"
          :set="(part, v) => updateProp(FLEX[part], v)"
        />
      </VExpansionPanelText>
    </VExpansionPanel>
  </VExpansionPanels>
</template>
