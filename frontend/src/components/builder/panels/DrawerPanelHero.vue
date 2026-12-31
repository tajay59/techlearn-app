<script setup lang="ts">
import { computed, ref } from 'vue'
import { useBuilderStore } from '@/stores/builder'
import type { BlockStyle, HeroBlock } from '@/types/tutorial'
import type { HeroProps } from '@/types/blocks/hero'
import ColorAlphaPicker from '@/components/shared/ColorAlphaPicker.vue'
import TitleConfigPanel from './TitleConfigPanel.vue'
import HeroBadgeFields from './hero/HeroBadgeFields.vue'
import HeroButtonFields from './hero/HeroButtonFields.vue'
import HeroSideImageFields from './hero/HeroSideImageFields.vue'
import BackgroundType from './parts/BackgroundType.vue'
import BorderFields from './parts/BorderFields.vue'
import ContentLayoutFields from './parts/ContentLayoutFields.vue'
import GradientFields, { type GradientStop } from './parts/GradientFields.vue'
import OverlayFields from './parts/OverlayFields.vue'
import PickedMedia from './parts/PickedMedia.vue'
import SidesFields, { type Side } from './parts/SidesFields.vue'
import SwitchRow from './parts/SwitchRow.vue'
import VideoFields from './parts/VideoFields.vue'

const props = defineProps<{ block: HeroBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as HeroProps)

function update(key: keyof HeroProps, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}
const styleVal = (key: keyof BlockStyle) => (props.block.style?.[key] as string) ?? ''
const updateStyle = (key: keyof BlockStyle, value: string) =>
  builder.updateStyle(props.block.id, key, value)

// One group open at a time
const tab = ref('component')
const openSections = ref<string | undefined>('title')
const openButton = ref<string | undefined>(undefined)
const openContainerSections = ref<string | undefined>('c-bg')

// ── Background ─────────────────────────────────────────────────────────────

const DEFAULT_STOPS: GradientStop[] = [
  { color: '#1e1b4b', position: 0 },
  { color: '#4c1d95', position: 100 },
]
const bgType = computed(() => (p.value.bgType as string) ?? 'solid')
const stops = computed(
  () => (p.value.bgGradientStops as GradientStop[] | undefined) ?? DEFAULT_STOPS,
)
const angle = computed(() => (p.value.bgGradientAngle as number) ?? 135)

/** The hero shows `bgGradient`; the stops and the angle are kept to edit it again. */
function writeGradient(to: GradientStop[], deg: number) {
  update(
    'bgGradient',
    `linear-gradient(${deg}deg, ${to.map(s => `${s.color} ${s.position}%`).join(', ')})`,
  )
}
function setBgType(type: 'solid' | 'gradient' | 'image' | 'video') {
  update('bgType', type)
  if (type !== 'gradient') return
  if (!p.value.bgGradientStops) update('bgGradientStops', stops.value)
  writeGradient(stops.value, angle.value)
}
function setStops(value: GradientStop[]) {
  update('bgGradientStops', value)
  writeGradient(value, angle.value)
}
function setAngle(value: number) {
  update('bgGradientAngle', value)
  writeGradient(stops.value, value)
}

const ANIMATIONS = [
  { value: 'ken-burns-in', label: 'Ken Burns In', desc: 'Slow zoom in', icon: 'zoom_in' },
  { value: 'ken-burns-out', label: 'Ken Burns Out', desc: 'Slow zoom out', icon: 'zoom_out' },
  { value: 'drift', label: 'Drift', desc: 'Pan left ↔ right', icon: 'swap_horiz' },
  {
    value: 'pulse',
    label: 'Pulse',
    desc: 'Gentle brightness',
    icon: 'brightness_medium_outline',
  },
] as const
const animated = computed(() => !!p.value.bgImageAnimation && p.value.bgImageAnimation !== 'none')

// ── Layout ─────────────────────────────────────────────────────────────────

const BORDER = {
  width: 'borderWidth',
  style: 'borderStyle',
  color: 'borderColor',
  radius: 'borderRadius',
} as const
const FLEX = {
  justify: 'contentJustifyContent',
  align: 'contentAlignItems',
  wrap: 'contentFlexWrap',
  gap: 'contentGap',
} as const
const sideKey = (name: 'wrapperPadding' | 'wrapperMargin', side: Side) =>
  (side === 'all' ? name : name + side[0].toUpperCase() + side.slice(1)) as keyof HeroProps
</script>

<template>
  <div>
    <VTabs v-model="tab">
      <VTab value="component">Component</VTab>
      <VTab value="container">Container</VTab>
    </VTabs>

    <VTabsWindow v-model="tab">
      <VTabsWindowItem value="component">
        <VExpansionPanels v-model="openSections">
          <VExpansionPanel value="badge">
            <VExpansionPanelTitle>Badge</VExpansionPanelTitle>
            <VExpansionPanelText>
              <HeroBadgeFields :p="p" :update="update" />
            </VExpansionPanelText>
          </VExpansionPanel>

          <VExpansionPanel value="title">
            <VExpansionPanelTitle>Title</VExpansionPanelTitle>
            <VExpansionPanelText class="insp-flush">
              <TitleConfigPanel
                :blockId="block.id"
                configKey="titleConfig"
                label="Title"
                defaultTag="h2"
                :modelValue="p.titleConfig"
                :heroProps="p"
              />
            </VExpansionPanelText>
          </VExpansionPanel>

          <VExpansionPanel value="subtitle">
            <VExpansionPanelTitle>Subtitle</VExpansionPanelTitle>
            <VExpansionPanelText class="insp-flush">
              <SwitchRow
                class="px-4 pb-2"
                label="Visible"
                :on="p.subtitleVisible ?? true"
                @change="v => update('subtitleVisible', v)"
              />
              <TitleConfigPanel
                :blockId="block.id"
                configKey="subtitleConfig"
                label="Subtitle"
                defaultTag="p"
                :modelValue="p.subtitleConfig"
                :heroProps="p"
              />
            </VExpansionPanelText>
          </VExpansionPanel>

          <VExpansionPanel value="cta">
            <VExpansionPanelTitle>CTA Buttons</VExpansionPanelTitle>
            <VExpansionPanelText class="insp-flush">
              <div class="px-4 pb-4" role="group" aria-label="Layout">
                <div class="insp-label">Layout</div>
                <div class="insp-toggle">
                  <button
                    v-for="d in ['horizontal', 'vertical'] as const"
                    :key="d"
                    type="button"
                    class="capitalize"
                    :aria-pressed="(p.ctaDirection ?? 'horizontal') === d"
                    @click="update('ctaDirection', d)"
                  >
                    <AppIcon :icon="d === 'horizontal' ? 'table_rows' : 'view_column'" size="15" />
                    {{ d }}
                  </button>
                </div>
                <p class="insp-hint">
                  If a button's width is set to 100%, this layout toggle will have no effect on that
                  button.
                </p>
              </div>
              <VExpansionPanels v-model="openButton" class="insp-nested">
                <VExpansionPanel
                  v-for="which in ['cta', 'cta2'] as const"
                  :key="which"
                  :value="which"
                >
                  <VExpansionPanelTitle>
                    <span class="flex-1">{{
                      which === 'cta' ? 'Primary' : 'Secondary'
                    }}</span></VExpansionPanelTitle
                  >
                  <div class="insp-actions">
                    <VSwitch
                      :model-value="p[`${which}Visible`] ?? which === 'cta'"
                      :aria-label="`Show the ${which === 'cta' ? 'primary' : 'secondary'} button`"
                      @update:model-value="v => update(`${which}Visible`, v)"
                    />
                  </div>
                  <VExpansionPanelText>
                    <HeroButtonFields :which="which" :p="p" :update="update" />
                  </VExpansionPanelText>
                </VExpansionPanel>
              </VExpansionPanels>
            </VExpansionPanelText>
          </VExpansionPanel>
        </VExpansionPanels>
      </VTabsWindowItem>

      <VTabsWindowItem value="container">
        <VExpansionPanels v-model="openContainerSections">
          <VExpansionPanel value="c-bg">
            <VExpansionPanelTitle>Background</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-4">
                <BackgroundType :type="bgType" @change="setBgType" />

                <div v-if="bgType === 'solid'">
                  <ColorAlphaPicker
                    :model-value="styleVal('backgroundColor')"
                    label="Background"
                    placeholder="#1e3a5f"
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
                  :raw="(p.bgGradient as string) ?? ''"
                  @stops="setStops"
                  @angle="setAngle"
                  @raw="v => update('bgGradient', v)"
                />

                <template v-else-if="bgType === 'image'">
                  <PickedMedia
                    :block-id="block.id"
                    :src="(p.bgImage as string) ?? ''"
                    :current="
                      (p.bgImage as string)?.startsWith('/media/')
                        ? (p.bgImage as string).replace('/media/', '')
                        : undefined
                    "
                    @select="id => update('bgImage', `/media/${id}`)"
                    @remove="update('bgImage', '')"
                  />
                  <div>
                    <div class="insp-label">Or enter URL</div>
                    <VTextField
                      :model-value="(p.bgImage as string) ?? ''"
                      placeholder="https://…"
                      aria-label="Image URL"
                      @update:model-value="v => update('bgImage', v)"
                    />
                  </div>
                  <div role="group" aria-label="Image fit">
                    <div class="insp-label">Image fit</div>
                    <div class="insp-toggle">
                      <button
                        v-for="fit in ['cover', 'contain', 'center'] as const"
                        :key="fit"
                        type="button"
                        class="capitalize"
                        :aria-pressed="(p.bgFit ?? 'cover') === fit"
                        @click="update('bgFit', fit)"
                      >
                        {{ fit }}
                      </button>
                    </div>
                  </div>
                </template>

                <VideoFields
                  v-else-if="bgType === 'video'"
                  :block-id="block.id"
                  :video="p.bgVideoAssetId as string"
                  :poster="p.bgVideoPosterAssetId as string"
                  :autoplay="p.bgVideoAutoplay !== false"
                  :muted="p.bgVideoMuted !== false"
                  :loop="p.bgVideoLoop !== false"
                  @video="id => update('bgVideoAssetId', id)"
                  @poster="id => update('bgVideoPosterAssetId', id)"
                  @autoplay="v => update('bgVideoAutoplay', v)"
                  @muted="v => update('bgVideoMuted', v)"
                  @loop="v => update('bgVideoLoop', v)"
                />

                <OverlayFields
                  v-if="bgType === 'image' || bgType === 'video'"
                  :color="(p.overlayColor as string) ?? ''"
                  :opacity="(p.overlayOpacity as number) ?? 0.4"
                  @color="v => update('overlayColor', v)"
                  @opacity="v => update('overlayOpacity', v)"
                />

                <div v-if="bgType === 'image'" class="insp-part">
                  <SwitchRow
                    label="Animation"
                    :on="animated"
                    @change="v => update('bgImageAnimation', v ? 'ken-burns-in' : 'none')"
                  />
                  <div v-if="animated" class="mt-2 grid grid-cols-2 gap-2">
                    <button
                      v-for="anim in ANIMATIONS"
                      :key="anim.value"
                      type="button"
                      class="insp-cell !block p-2.5 text-left"
                      :aria-pressed="p.bgImageAnimation === anim.value"
                      @click="update('bgImageAnimation', anim.value)"
                    >
                      <AppIcon :icon="anim.icon" size="18" />
                      <span class="mt-1 block text-[13px] font-medium">{{ anim.label }}</span>
                      <span class="block text-[12px] text-b-muted">{{ anim.desc }}</span>
                    </button>
                  </div>
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <VExpansionPanel value="c-layout">
            <VExpansionPanelTitle>Layout</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-4">
                <div role="group" aria-label="Content alignment">
                  <div class="insp-label">Content alignment</div>
                  <div class="insp-toggle">
                    <button
                      v-for="a in ['left', 'center', 'right'] as const"
                      :key="a"
                      type="button"
                      :title="a"
                      :aria-pressed="(p.contentAlignment ?? 'center') === a"
                      @click="update('contentAlignment', a)"
                    >
                      <AppIcon :icon="`format_align_${a}`" size="18" />
                    </button>
                  </div>
                </div>
                <div>
                  <div class="insp-label">Min height</div>
                  <VTextField
                    :model-value="(p.minHeight as string) ?? ''"
                    placeholder="300px"
                    aria-label="Min height"
                    @update:model-value="v => update('minHeight', v)"
                  />
                </div>
                <div class="grid grid-cols-2 gap-3">
                  <div>
                    <div class="insp-label">Width</div>
                    <VTextField
                      :model-value="styleVal('width')"
                      placeholder="100%"
                      aria-label="Width"
                      @update:model-value="v => updateStyle('width', v)"
                    />
                  </div>
                  <div>
                    <div class="insp-label">Height</div>
                    <VTextField
                      :model-value="styleVal('height')"
                      placeholder="auto"
                      aria-label="Height"
                      @update:model-value="v => updateStyle('height', v)"
                    />
                  </div>
                </div>
                <BorderFields
                  class="insp-part"
                  :value="part => (p[BORDER[part]] as string) ?? ''"
                  :set="(part, v) => update(BORDER[part], v)"
                  radius-placeholder="1rem"
                />
                <SidesFields
                  class="insp-part"
                  label="Padding"
                  :value="side => (p[sideKey('wrapperPadding', side)] as string) ?? ''"
                  :set="(side, v) => update(sideKey('wrapperPadding', side), v)"
                />
                <SidesFields
                  class="insp-part"
                  label="Margin"
                  :value="side => (p[sideKey('wrapperMargin', side)] as string) ?? ''"
                  :set="(side, v) => update(sideKey('wrapperMargin', side), v)"
                />
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <VExpansionPanel value="c-sideimage">
            <VExpansionPanelTitle>Side Image</VExpansionPanelTitle>
            <VExpansionPanelText>
              <HeroSideImageFields :block-id="block.id" :p="p" :update="update" />
            </VExpansionPanelText>
          </VExpansionPanel>

          <VExpansionPanel value="c-flex">
            <VExpansionPanelTitle>Content Layout</VExpansionPanelTitle>
            <VExpansionPanelText>
              <p class="insp-hint !mt-0 mb-3">
                Controls the flex column containing title, subtitle &amp; buttons
              </p>
              <ContentLayoutFields
                :value="part => (p[FLEX[part]] as string) ?? ''"
                :set="(part, v) => update(FLEX[part], v)"
              />
            </VExpansionPanelText>
          </VExpansionPanel>
        </VExpansionPanels>
      </VTabsWindowItem>
    </VTabsWindow>
  </div>
</template>
