<template>
  <div
    :data-block-id="block.id"
    class="gs-block block-box group relative cursor-pointer rounded-brand border-2 transition-[border-color]"
    :class="{
      'border-brand': selected && !preview,
      'border-transparent hover:border-b-border2': !selected && !preview,
      'border-transparent': preview,
      'opacity-50': !block.visible && !preview,
    }"
    :style="blockWrapperStyle"
    @click.stop="emit('select')"
  >
    <!-- Drag handle (edit mode only): shown on hover, for the selected block, and
         when the keyboard reaches its buttons -->
    <div
      v-if="!preview"
      class="absolute inset-x-0 top-0 z-10 flex h-8 cursor-grab items-center gap-1.5 bg-brand pl-2 pr-1 font-sans text-brand-on opacity-0 transition-opacity focus-within:opacity-100 group-hover:opacity-100"
      :class="selected && '!opacity-100'"
    >
      <AppIcon icon="drag_indicator" size="16" />
      <AppIcon :icon="icon(block.type)" size="16" />
      <span class="mr-auto truncate text-[12.5px] font-medium">{{ blockTitle(block) }}</span>
      <button
        v-for="way in MOVES"
        :key="way.by"
        type="button"
        class="grid size-7 cursor-pointer place-items-center rounded-chip hover:bg-brand-on/15 focus-visible:!outline-offset-[-3px] focus-visible:!outline-brand-on disabled:cursor-default disabled:opacity-40"
        :title="way.title"
        :aria-label="`Move ${blockTitle(block)} ${way.by < 0 ? 'up' : 'down'}`"
        :data-move="way.by"
        :disabled="way.by < 0 ? first : last"
        @click.stop="emit('move', way.by)"
      >
        <AppIcon :icon="way.icon" size="16" />
      </button>
      <button
        type="button"
        data-edit
        class="grid size-7 cursor-pointer place-items-center rounded-chip hover:bg-brand-on/15 focus-visible:!outline-offset-[-3px] focus-visible:!outline-brand-on"
        title="Edit block"
        :aria-label="`Edit ${blockTitle(block)}`"
        @click.stop="ui.showDrawer(block)"
      >
        <AppIcon icon="edit" size="16" />
      </button>
      <button
        type="button"
        class="grid size-7 cursor-pointer place-items-center rounded-chip hover:bg-brand-on/15 focus-visible:!outline-offset-[-3px] focus-visible:!outline-brand-on"
        title="Duplicate block"
        :aria-label="`Duplicate ${blockTitle(block)}`"
        @click.stop="emit('duplicate')"
      >
        <AppIcon icon="content_copy" size="16" />
      </button>
      <button
        type="button"
        class="grid size-7 cursor-pointer place-items-center rounded-chip hover:bg-brand-on/15 focus-visible:!outline-offset-[-3px] focus-visible:!outline-brand-on"
        title="Remove block"
        :aria-label="`Remove ${blockTitle(block)}`"
        @click.stop="emit('remove')"
      >
        <AppIcon icon="close" size="16" />
      </button>
    </div>

    <p
      v-if="!preview && droppedFonts.length"
      class="absolute bottom-1 right-1 z-10 flex items-center gap-1 rounded-chip px-2 py-1 bg-st-warning-tint text-st-warning font-sans text-xs font-medium"
    >
      <AppIcon icon="warning_outline" size="16" class="flex-none" />
      No longer offered: {{ droppedFonts.join(', ') }}
    </p>

    <!-- Block content -->
    <div
      class="block-content"
      :class="{
        'overflow-hidden':
          block.type !== 'button' && block.type !== 'accordion' && block.type !== 'flashcard_deck',
        'h-full': block.type !== 'hero',
        'pt-8': !preview && block.type !== 'hero',
      }"
    >
      <BuilderHero v-if="block.type === 'hero'" :block="block" :preview="preview" />
      <BuilderSectionHeading
        v-else-if="block.type === 'section_heading'"
        :block="block"
        :preview="preview"
      />
      <BuilderHeading v-else-if="block.type === 'heading'" :block="block" :preview="preview" />
      <BuilderParagraph v-else-if="block.type === 'paragraph'" :block="block" :preview="preview" />
      <BuilderCallout v-else-if="block.type === 'callout'" :block="block" :preview="preview" />
      <BuilderNote v-else-if="block.type === 'note'" :block="block" :preview="preview" />
      <BuilderImage v-else-if="block.type === 'image'" :block="block" :preview="preview" />
      <BuilderVideo v-else-if="block.type === 'video'" :block="block" :preview="preview" />
      <BuilderCodeBlock v-else-if="block.type === 'code_block'" :block="block" :preview="preview" />
      <BuilderTable v-else-if="block.type === 'table'" :block="block" :preview="preview" />
      <BuilderPdfViewer v-else-if="block.type === 'pdf_viewer'" :block="block" :preview="preview" />
      <BuilderDownload v-else-if="block.type === 'download'" :block="block" :preview="preview" />
      <BuilderButton v-else-if="block.type === 'button'" :block="block" :preview="preview" />
      <BuilderMath v-else-if="block.type === 'math_equation'" :block="block" :preview="preview" />
      <BuilderMermaid v-else-if="block.type === 'mermaid'" :block="block" :preview="preview" />
      <BuilderHtmlEmbed v-else-if="block.type === 'html_embed'" :block="block" :preview="preview" />
      <BuilderQuiz v-else-if="block.type === 'quiz'" :block="block" :preview="preview" />
      <BuilderPoll v-else-if="block.type === 'poll'" :block="block" :preview="preview" />
      <BuilderTabs v-else-if="block.type === 'tabs'" :block="block" :preview="preview" />
      <BuilderAccordion v-else-if="block.type === 'accordion'" :block="block" :preview="preview" />
      <BuilderTimeline v-else-if="block.type === 'timeline'" :block="block" :preview="preview" />
      <!-- Live values in the preview, from the same blocks readers get -->
      <ViewerBlock
        v-else-if="preview && LIVE_TYPES.has(block.type)"
        :block="block"
        :tutorial-id="builder.tutorialId ?? ''"
      />
      <BuilderMqttChart v-else-if="block.type === 'mqtt_chart'" :block="block" :preview="preview" />
      <BuilderMqttValue v-else-if="block.type === 'mqtt_value'" :block="block" :preview="preview" />
      <BuilderMqttGauge v-else-if="block.type === 'mqtt_gauge'" :block="block" :preview="preview" />
      <BuilderSensorFeed
        v-else-if="block.type === 'sensor_feed'"
        :block="block"
        :preview="preview"
      />
      <BuilderSimulation
        v-else-if="SIM_TYPES.includes(block.type)"
        :block="block"
        :preview="preview"
      />
      <BuilderCarousel v-else-if="block.type === 'carousel'" :block="block" :preview="preview" />
      <BuilderFlashcardDeck
        v-else-if="block.type === 'flashcard_deck'"
        :block="block"
        :preview="preview"
      />
      <BuilderProcedure v-else-if="block.type === 'procedure'" :block="block" :preview="preview" />
      <BuilderImageHotspot
        v-else-if="block.type === 'image_hotspot'"
        :block="block"
        :preview="preview"
      />
      <BuilderComparisonTable
        v-else-if="block.type === 'comparison_table'"
        :block="block"
        :preview="preview"
      />
      <BuilderAnnotatedCode
        v-else-if="block.type === 'annotated_code'"
        :block="block"
        :preview="preview"
      />
      <BuilderSerialMonitor
        v-else-if="block.type === 'serial_monitor'"
        :block="block"
        :preview="preview"
      />

      <!-- Unknown / fallback -->
      <div
        v-else
        class="flex h-full flex-col items-center justify-center gap-1.5 px-3 py-4 font-sans text-b-muted"
      >
        <AppIcon :icon="icon(block.type)" size="24" />
        <span class="text-[13px] font-medium capitalize text-b-ink2">{{
          block.type.replace(/_/g, ' ')
        }}</span>
        <span
          v-if="(block.props as any).topic || (block.props as any).embed_url"
          class="max-w-[240px] truncate font-mono text-[12px]"
          >{{ (block.props as any).topic || (block.props as any).embed_url }}</span
        >
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { AnyBlock } from '@/types/tutorial'
import { blockTitle } from '@/utils/blockTitle'
import { useBuilderStore } from '@/stores/builder'
import { useBuilderUIStore } from '@/stores/builderUI'
import ViewerBlock from '@/components/viewer/ViewerBlock.vue'
import BuilderHero from './blocks/BuilderHero.vue'
import BuilderSectionHeading from './blocks/BuilderSectionHeading.vue'
import BuilderHeading from './blocks/BuilderHeading.vue'
import BuilderParagraph from './blocks/BuilderParagraph.vue'
import BuilderCallout from './blocks/BuilderCallout.vue'
import BuilderNote from './blocks/BuilderNote.vue'
import BuilderImage from './blocks/BuilderImage.vue'
import BuilderVideo from './blocks/BuilderVideo.vue'
import BuilderCodeBlock from './blocks/BuilderCodeBlock.vue'
import BuilderTable from './blocks/BuilderTable.vue'
import BuilderPdfViewer from './blocks/BuilderPdfViewer.vue'
import BuilderDownload from './blocks/BuilderDownload.vue'
import BuilderButton from './blocks/BuilderButton.vue'
import BuilderMath from './blocks/BuilderMath.vue'
import BuilderMermaid from './blocks/BuilderMermaid.vue'
import BuilderHtmlEmbed from './blocks/BuilderHtmlEmbed.vue'
import BuilderQuiz from './blocks/BuilderQuiz.vue'
import BuilderPoll from './blocks/BuilderPoll.vue'
import BuilderTabs from './blocks/BuilderTabs.vue'
import BuilderAccordion from './blocks/BuilderAccordion.vue'
import BuilderTimeline from './blocks/BuilderTimeline.vue'
import BuilderMqttChart from './blocks/BuilderMqttChart.vue'
import BuilderMqttValue from './blocks/BuilderMqttValue.vue'
import BuilderMqttGauge from './blocks/BuilderMqttGauge.vue'
import BuilderSensorFeed from './blocks/BuilderSensorFeed.vue'
import BuilderSimulation from './blocks/BuilderSimulation.vue'
import BuilderCarousel from './blocks/BuilderCarousel.vue'
import BuilderFlashcardDeck from './blocks/BuilderFlashcardDeck.vue'
import BuilderProcedure from './blocks/BuilderProcedure.vue'
import BuilderImageHotspot from './blocks/BuilderImageHotspot.vue'
import BuilderComparisonTable from './blocks/BuilderComparisonTable.vue'
import BuilderAnnotatedCode from './blocks/BuilderAnnotatedCode.vue'
import BuilderSerialMonitor from './blocks/BuilderSerialMonitor.vue'

import { computed } from 'vue'
import { blockBox } from '@/utils/blockBox'
import { blockStyle } from '@/utils/blockStyle'
import { droppedFontsIn } from '@/utils/tutorialFonts'
const ui = useBuilderUIStore()
const builder = useBuilderStore()

const LIVE_TYPES = new Set<string>(['mqtt_chart', 'mqtt_value', 'mqtt_gauge', 'sensor_feed'])

const props = defineProps<{
  block: AnyBlock
  selected: boolean
  preview: boolean
  first?: boolean
  last?: boolean
}>()

const droppedFonts = computed(() => droppedFontsIn([props.block.style, props.block.props]))

const HERO_STRIP_KEYS = new Set([
  'backgroundColor',
  'padding',
  'paddingTop',
  'paddingRight',
  'paddingBottom',
  'paddingLeft',
  'borderWidth',
  'borderStyle',
  'borderColor',
])

const blockWrapperStyle = computed(() => {
  if (props.block.type !== 'hero') return blockBox(props.block)
  const entries = Object.entries(blockStyle(props.block.style))
  // Hero always manages its own background and padding — strip all from wrapper
  return Object.fromEntries(entries.filter(([k]) => !HERO_STRIP_KEYS.has(k)))
})

const emit = defineEmits<{
  (e: 'select'): void
  (e: 'duplicate'): void
  (e: 'remove'): void
  (e: 'move', by: -1 | 1): void
}>()

const MOVES = [
  { by: -1, title: 'Move up (Alt+Up)', icon: 'arrow_upward' },
  { by: 1, title: 'Move down (Alt+Down)', icon: 'arrow_downward' },
] as const

const TYPE_ICON: Record<string, string> = {
  hero: 'web_asset',
  section_heading: 'format_list_numbered',
  heading: 'title',
  paragraph: 'notes',
  callout: 'info',
  note: 'sticky_note_2',
  image: 'image',
  video: 'play_circle',
  table: 'table_chart',
  pdf_viewer: 'picture_as_pdf',
  download: 'download',
  code_block: 'code',
  mermaid: 'schema',
  math_equation: 'functions',
  html_embed: 'html',
  quiz: 'quiz',
  poll: 'ballot',
  tabs: 'tab',
  accordion: 'expand_circle_down',
  timeline: 'timeline',
  button: 'smart_button',
  carousel: 'slideshow',
  flashcard_deck: 'style',
  procedure: 'checklist',
  image_hotspot: 'touch_app',
  comparison_table: 'table_view',
  annotated_code: 'data_object',
  serial_monitor: 'terminal',
  animation: 'animation',
  mqtt_chart: 'show_chart',
  mqtt_value: 'numbers',
  mqtt_gauge: 'speed',
  sensor_feed: 'sensors',
  sim_electronics: 'electric_bolt',
  sim_physics: 'science',
  sim_embedded: 'memory',
  sim_signal: 'graphic_eq',
  sim_weather: 'cloud',
  sim_control: 'settings_input_component',
  model_3d: 'view_in_ar',
  map_interactive: 'map',
  highcharts_static: 'bar_chart',
  telemetry_dashboard: 'dashboard',
  poll_results: 'bar_chart',
}

function icon(type: string) {
  return TYPE_ICON[type] ?? 'widgets'
}

const SIM_TYPES = [
  'sim_electronics',
  'sim_physics',
  'sim_embedded',
  'sim_signal',
  'sim_weather',
  'sim_control',
]
</script>

<style scoped>
.gs-block {
  min-height: 60px;
}
</style>
