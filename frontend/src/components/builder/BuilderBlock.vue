<template>
  <div
    class="gs-block relative rounded-xl border-2 transition-all cursor-pointer group"
    :class="{
      'border-blue-500 shadow-lg shadow-blue-100': selected && !preview,
      'border-transparent hover:border-gray-300': !selected && !preview,
      'border-transparent': preview,
      'opacity-50': !block.visible && !preview,
    }"
    :style="blockWrapperStyle"
    @click.stop="emit('select')"
  >
    <!-- Drag handle (edit mode only) -->
    <div
      v-if="!preview"
      class="absolute top-0 left-0 right-0 h-8 flex items-center justify-between px-3 rounded-t-lg cursor-grab opacity-0 group-hover:opacity-100 transition-opacity z-10"
      :class="selected ? 'bg-blue-500 opacity-100' : 'bg-gray-800/70'"
    >
      <div class="flex items-center gap-1.5">
        <AppIcon icon="drag_indicator" class="text-[14px] text-white/70" />
        <AppIcon :icon="icon(block.type)" class="text-[14px] text-white/80" />
        <span class="text-xs text-white/90 font-medium truncate max-w-[140px]">{{
          label(block)
        }}</span>
      </div>
      <div class="flex items-center gap-0.5">
        <VBtn
          icon
          size="x-small"
          variant="text"
          class="text-white/70 hover:text-white hover:bg-white/20!"
          title="Edit block"
          @click.stop="ui.showDrawer(block)"
        >
          <AppIcon icon="edit" class="text-[14px]" />
        </VBtn>
        <VBtn
          icon
          size="x-small"
          variant="text"
          class="text-white/70 hover:text-white hover:bg-white/20!"
          title="Remove block"
          @click.stop="emit('remove')"
        >
          <AppIcon icon="close" class="text-[14px]" />
        </VBtn>
      </div>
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
        class="flex flex-col items-center justify-center gap-2 text-gray-400 h-full py-4 px-3"
      >
        <AppIcon :icon="icon(block.type)" class="text-3xl text-gray-300" />
        <span class="text-xs font-medium text-gray-500 capitalize">{{
          block.type.replace(/_/g, ' ')
        }}</span>
        <span v-if="(block.props as any).topic" class="text-[10px] text-gray-300 font-mono">{{
          (block.props as any).topic
        }}</span>
        <span
          v-else-if="(block.props as any).embed_url"
          class="text-[10px] text-gray-300 truncate max-w-[200px]"
          >{{ (block.props as any).embed_url }}</span
        >
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderUIStore } from '@/stores/builderUI'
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
import { droppedFontsIn } from '@/utils/tutorialFonts'
const ui = useBuilderUIStore()

const props = defineProps<{
  block: AnyBlock
  selected: boolean
  preview: boolean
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
  if (!props.block.style) return {}
  const entries = Object.entries(props.block.style).filter(([, v]) => v)
  if (props.block.type !== 'hero') {
    // backgroundColor is handled by each block component via bgOverride — keep wrapper transparent
    return Object.fromEntries(entries.filter(([k]) => k !== 'backgroundColor'))
  }
  // Hero always manages its own background and padding — strip all from wrapper
  return Object.fromEntries(entries.filter(([k]) => !HERO_STRIP_KEYS.has(k)))
})

const emit = defineEmits<{
  (e: 'select'): void
  (e: 'remove'): void
}>()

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

function label(block: AnyBlock) {
  const bp = block.props as Record<string, unknown>
  return (bp.title || bp.text || bp.label || bp.topic || block.type) as string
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
  background: rgba(255, 255, 255, 0); /* background: white;  */
  min-height: 60px;
}
</style>
