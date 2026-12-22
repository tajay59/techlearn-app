<script setup lang="ts">
import { computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import ViewerHero from './blocks/ViewerHero.vue'
import ViewerSectionHeading from './blocks/ViewerSectionHeading.vue'
import ViewerHeading from './blocks/ViewerHeading.vue'
import ViewerParagraph from './blocks/ViewerParagraph.vue'
import ViewerCallout from './blocks/ViewerCallout.vue'
import ViewerNote from './blocks/ViewerNote.vue'
import ViewerImage from './blocks/ViewerImage.vue'
import ViewerVideo from './blocks/ViewerVideo.vue'
import ViewerCodeBlock from './blocks/ViewerCodeBlock.vue'
import ViewerTable from './blocks/ViewerTable.vue'
import ViewerPdfViewer from './blocks/ViewerPdfViewer.vue'
import ViewerDownload from './blocks/ViewerDownload.vue'
import ViewerButton from './blocks/ViewerButton.vue'
import ViewerMath from './blocks/ViewerMath.vue'
import ViewerMermaid from './blocks/ViewerMermaid.vue'
import ViewerHtmlEmbed from './blocks/ViewerHtmlEmbed.vue'
import ViewerQuiz from './blocks/ViewerQuiz.vue'
import ViewerAccordion from './blocks/ViewerAccordion.vue'
import ViewerTabs from './blocks/ViewerTabs.vue'
import ViewerTimeline from './blocks/ViewerTimeline.vue'
import ViewerPoll from './blocks/ViewerPoll.vue'
import ViewerSensorFeed from './blocks/ViewerSensorFeed.vue'
import ViewerMqttValue from './blocks/ViewerMqttValue.vue'
import ViewerMqttGauge from './blocks/ViewerMqttGauge.vue'
import ViewerMqttChart from './blocks/ViewerMqttChart.vue'
import ViewerCarousel from './blocks/ViewerCarousel.vue'
import ViewerFlashcardDeck from './blocks/ViewerFlashcardDeck.vue'
import ViewerProcedure from './blocks/ViewerProcedure.vue'
import ViewerImageHotspot from './blocks/ViewerImageHotspot.vue'
import ViewerComparisonTable from './blocks/ViewerComparisonTable.vue'
import ViewerAnnotatedCode from './blocks/ViewerAnnotatedCode.vue'
import ViewerSerialMonitor from './blocks/ViewerSerialMonitor.vue'
import ErrorBoundary from '@/components/shared/ErrorBoundary.vue'
import { declaredProps } from '@/utils/blockProps'
import { simHeight } from '@/utils/simulation'

const props = defineProps<{ block: AnyBlock; tutorialId: string }>()

// Author data: each component below is given only the props it declares
// (declaredProps), never the rest as HTML attributes (Security model TH-63).
const p = computed(() => props.block.props as Record<string, any>)

function parseHighlightLines(v: unknown): number[] {
  if (!v) return []
  if (Array.isArray(v)) return v as number[]
  const result: number[] = []
  for (const part of String(v).split(',')) {
    const m = part.trim().match(/^(\d+)(?:-(\d+))?$/)
    if (!m) continue
    const start = parseInt(m[1])
    const end = m[2] ? parseInt(m[2]) : start
    for (let i = start; i <= end; i++) result.push(i)
  }
  return result
}

const blockStyle = computed(() =>
  props.block.style
    ? Object.fromEntries(Object.entries(props.block.style).filter(([, v]) => v != null && v !== ''))
    : {},
)

const bgOverride = computed(
  () => (blockStyle.value.backgroundColor as string | undefined) || undefined,
)

const heroManagesOwnBg = computed(() => {
  if (props.block.type !== 'hero') return false
  const bgType = (props.block.props as any).bgType
  return bgType === 'gradient' || bgType === 'image' || bgType === 'video'
})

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
const HERO_PADDING_KEYS = new Set([
  'padding',
  'paddingTop',
  'paddingRight',
  'paddingBottom',
  'paddingLeft',
  'borderWidth',
  'borderStyle',
  'borderColor',
])

const wrapperStyle = computed(() => {
  if (props.block.type !== 'hero') {
    return bgOverride.value
      ? Object.fromEntries(
          Object.entries(blockStyle.value).filter(([k]) => k !== 'backgroundColor'),
        )
      : blockStyle.value
  }
  if (heroManagesOwnBg.value) {
    return Object.fromEntries(
      Object.entries(blockStyle.value).filter(([k]) => !HERO_STRIP_KEYS.has(k)),
    )
  }
  // solid: strip padding, keep backgroundColor as bgOverride
  return Object.fromEntries(
    Object.entries(blockStyle.value).filter(([k]) => !HERO_PADDING_KEYS.has(k)),
  )
})

const SIM_TYPES = [
  'sim_electronics',
  'sim_physics',
  'sim_embedded',
  'sim_signal',
  'sim_weather',
  'sim_control',
]

// Simulations are third-party pages: https only, never this site's own origin,
// and never allow-same-origin together with allow-scripts (ADR-0010).
function simSrc(src: unknown): string {
  if (typeof src !== 'string' || !src) return ''
  try {
    const url = new URL(src)
    return url.protocol === 'https:' && url.origin !== window.location.origin ? url.href : ''
  } catch {
    return ''
  }
}
</script>

<template>
  <ErrorBoundary>
    <div :style="wrapperStyle" :class="wrapperStyle.width ? '' : 'w-full'">
      <ViewerHero
        v-if="block.type === 'hero'"
        v-bind="declaredProps(ViewerHero, p)"
        :bg-override="heroManagesOwnBg ? undefined : bgOverride"
      />

      <ViewerSectionHeading
        v-else-if="block.type === 'section_heading'"
        v-bind="declaredProps(ViewerSectionHeading, p)"
        :bg-override="bgOverride"
      />

      <ViewerHeading
        v-else-if="block.type === 'heading'"
        v-bind="declaredProps(ViewerHeading, p)"
        :bg-override="bgOverride"
      />

      <ViewerParagraph
        v-else-if="block.type === 'paragraph'"
        v-bind="declaredProps(ViewerParagraph, p)"
        :bg-override="bgOverride"
      />

      <ViewerCallout
        v-else-if="block.type === 'callout'"
        v-bind="declaredProps(ViewerCallout, p)"
        :bg-override="bgOverride"
      />

      <ViewerNote
        v-else-if="block.type === 'note'"
        v-bind="declaredProps(ViewerNote, p)"
        :bg-override="bgOverride"
      />

      <ViewerImage
        v-else-if="block.type === 'image'"
        v-bind="declaredProps(ViewerImage, p)"
        :asset-id="p.asset_id ?? p.assetId"
        :bg-override="bgOverride"
      />

      <ViewerVideo
        v-else-if="block.type === 'video'"
        v-bind="declaredProps(ViewerVideo, p)"
        :source-type="p.source_type"
        :embed-url="p.embed_url"
        :asset-id="p.asset_id ?? p.assetId"
        :bg-override="bgOverride"
      />

      <ViewerCodeBlock
        v-else-if="block.type === 'code_block'"
        :code="p.code"
        :language="p.language"
        :filename="p.filename"
        :line-numbers="(p.line_numbers ?? p.lineNumbers) !== false"
        :copy-button="(p.copy_button ?? p.showCopy) !== false"
        :theme="p.theme"
        :highlight-lines="parseHighlightLines(p.highlight_lines ?? p.highlightLines)"
        :line-height="p.line_height ?? p.lineHeight"
      />

      <ViewerTable
        v-else-if="block.type === 'table'"
        v-bind="declaredProps(ViewerTable, p)"
        :bg-override="bgOverride"
      />

      <ViewerPdfViewer
        v-else-if="block.type === 'pdf_viewer'"
        v-bind="declaredProps(ViewerPdfViewer, p)"
        :asset-id="p.asset_id ?? p.assetId"
        :initial-page="p.initial_page"
        :show-toolbar="p.show_toolbar"
        :allow-download="p.allow_download"
        :fill-container="p.fill_container"
        :bg-override="bgOverride"
      />

      <ViewerDownload
        v-else-if="block.type === 'download'"
        v-bind="declaredProps(ViewerDownload, p)"
        :asset-id="p.asset_id ?? p.assetId"
        :bg-override="bgOverride"
      />

      <ViewerButton v-else-if="block.type === 'button'" :block="block" />

      <ViewerMath
        v-else-if="block.type === 'math_equation'"
        :latex="p.latex ?? p.latex_source"
        :display-mode="p.display_mode !== false"
        :caption="p.caption"
        :bg-override="bgOverride"
      />

      <ViewerMermaid
        v-else-if="block.type === 'mermaid'"
        :source="p.code ?? p.diagram_source"
        :block-id="block.id"
        :caption="p.caption"
        :theme="p.theme"
        :bg-override="bgOverride"
      />

      <ViewerHtmlEmbed
        v-else-if="block.type === 'html_embed'"
        :html="p.html"
        :css="p.css"
        :js="p.js"
        :height="p.height"
        :bg-override="bgOverride"
      />

      <ViewerQuiz v-else-if="block.type === 'quiz'" :block="block" :tutorial-id="tutorialId" />

      <ViewerAccordion
        v-else-if="block.type === 'accordion'"
        :block="block"
        :tutorial-id="tutorialId"
      />

      <ViewerTabs v-else-if="block.type === 'tabs'" :block="block" :tutorial-id="tutorialId" />

      <ViewerTimeline v-else-if="block.type === 'timeline'" :block="block" />

      <ViewerPoll
        v-else-if="block.type === 'poll'"
        :question="p.question"
        :options="p.options"
        :multiple="p.multiple"
        :show-results-after="p.show_results_after"
        :bg-override="bgOverride"
      />

      <ViewerSensorFeed
        v-else-if="block.type === 'sensor_feed'"
        :broker-id="p.brokerId ?? p.broker_id ?? ''"
        :topics="p.topics ?? []"
        :display-mode="p.displayMode ?? p.display_mode"
        :title="p.title"
        :show-timestamps="p.showTimestamps ?? p.show_timestamps"
        :max-messages="p.maxMessages ?? p.max_messages"
        :value-key="p.valueKey ?? p.value_key"
      />

      <!-- ── Simulation iframes ─────────────────────────────────────────────── -->
      <div
        v-else-if="SIM_TYPES.includes(block.type)"
        class="w-full rounded-xl overflow-hidden border border-gray-200"
        :style="{ height: `${simHeight(p.height)}px` }"
      >
        <iframe
          sandbox="allow-scripts allow-forms"
          referrerpolicy="no-referrer"
          :allow="p.allowFullscreen === false ? undefined : 'fullscreen'"
          class="w-full h-full border-none"
          :title="p.title || 'Simulation'"
          :src="simSrc(p.src || p.embed_src)"
        />
      </div>

      <ViewerMqttValue
        v-else-if="block.type === 'mqtt_value'"
        :broker-id="p.brokerId ?? p.broker_id"
        :topic="p.topic"
        :label="p.label"
        :unit="p.unit"
        :decimal-places="p.decimalPlaces ?? p.decimals ?? p.decimal_places"
        :value-key="p.valueKey ?? p.value_key"
        :window-seconds="p.windowSeconds ?? p.window_seconds"
        :show-sparkline="p.showSparkline ?? p.show_sparkline"
        :show-stats="p.showStats ?? p.show_stats"
        :thresholds="p.thresholds"
      />

      <ViewerMqttGauge
        v-else-if="block.type === 'mqtt_gauge'"
        :broker-id="p.brokerId ?? p.broker_id"
        :topic="p.topic"
        :min="p.min"
        :max="p.max"
        :label="p.label"
        :unit="p.unit"
        :decimal-places="p.decimalPlaces ?? p.decimals ?? p.decimal_places"
        :value-key="p.valueKey ?? p.value_key"
        :color-zones="p.colorZones ?? p.color_zones"
      />

      <ViewerCarousel
        v-else-if="block.type === 'carousel'"
        v-bind="declaredProps(ViewerCarousel, p)"
        :bg-override="bgOverride"
      />

      <ViewerFlashcardDeck
        v-else-if="block.type === 'flashcard_deck'"
        :block="block"
        :tutorial-id="tutorialId"
      />

      <ViewerProcedure
        v-else-if="block.type === 'procedure'"
        :block="block"
        :tutorial-id="tutorialId"
      />

      <ViewerImageHotspot v-else-if="block.type === 'image_hotspot'" :block="block" />

      <ViewerComparisonTable v-else-if="block.type === 'comparison_table'" :block="block" />

      <ViewerSerialMonitor
        v-else-if="block.type === 'serial_monitor'"
        :lines="p.lines"
        :baud-rate="p.baud_rate"
        :char-delay-ms="p.char_delay_ms"
        :line-delay-ms="p.line_delay_ms"
        :typewriter="p.typewriter !== false"
        :cursor-style="p.cursor_style ?? 'block'"
        :loop="!!p.loop"
        :auto-play="!!p.auto_play"
        :show-toolbar="p.show_toolbar !== false"
        :height="p.height"
        :theme="p.theme ?? 'dark'"
        :font-size="p.font_size"
      />

      <ViewerAnnotatedCode
        v-else-if="block.type === 'annotated_code'"
        :code="p.code"
        :language="p.language"
        :filename="p.filename"
        :theme="p.theme"
        :line-numbers="p.line_numbers !== false"
        :annotations="p.annotations"
        :annotation-style="p.annotation_style ?? 'sidebar'"
        :line-height="p.line_height"
      />

      <ViewerMqttChart
        v-else-if="block.type === 'mqtt_chart'"
        :broker-id="p.brokerId ?? p.broker_id"
        :topic="p.topic"
        :topics="p.topics"
        :chart-type="p.chartType ?? p.chart_type"
        :window-seconds="p.windowSeconds ?? p.window_seconds"
        :y-label="p.yLabel ?? p.y_label"
        :title="p.title"
        :series-color="p.seriesColor ?? p.series_color"
        :tooltip-suffix="p.tooltipSuffix ?? p.tooltip_suffix"
        :value-key="p.valueKey ?? p.value_key"
        :max-points="p.maxPoints ?? p.max_points"
        :thresholds="p.thresholds"
      />

      <!-- ── Unknown / fallback ───────────────────────────────────────────────── -->
      <div
        v-else
        class="p-6 rounded-xl border border-dashed border-gray-200 text-center text-gray-600"
      >
        <AppIcon icon="widgets" class="text-2xl block mb-1 text-gray-300" />
        <p class="text-sm">{{ block.type }}</p>
      </div>
    </div>
  </ErrorBoundary>
</template>
