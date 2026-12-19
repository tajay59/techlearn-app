<script setup lang="ts">
import { computed, onMounted, onUnmounted } from 'vue'
import { useBuilderStore } from '@/stores/builder'
import { useBuilderUIStore } from '@/stores/builderUI'
import { storeToRefs } from 'pinia'
import DrawerPanelHero          from './panels/DrawerPanelHero.vue'
import DrawerPanelSectionHeading from './panels/DrawerPanelSectionHeading.vue'
import DrawerPanelHeading       from './panels/DrawerPanelHeading.vue'
import DrawerPanelParagraph     from './panels/DrawerPanelParagraph.vue'
import DrawerPanelCallout       from './panels/DrawerPanelCallout.vue'
import DrawerPanelNote          from './panels/DrawerPanelNote.vue'
import DrawerPanelImage         from './panels/DrawerPanelImage.vue'
import DrawerPanelVideo         from './panels/DrawerPanelVideo.vue'
import DrawerPanelCodeBlock     from './panels/DrawerPanelCodeBlock.vue'
import DrawerPanelTable         from './panels/DrawerPanelTable.vue'
import DrawerPanelPdfViewer     from './panels/DrawerPanelPdfViewer.vue'
import DrawerPanelDownload      from './panels/DrawerPanelDownload.vue'
import DrawerPanelButton        from './panels/DrawerPanelButton.vue'
import DrawerPanelMath          from './panels/DrawerPanelMath.vue'
import DrawerPanelMermaid       from './panels/DrawerPanelMermaid.vue'
import DrawerPanelHtmlEmbed     from './panels/DrawerPanelHtmlEmbed.vue'
import DrawerPanelQuiz          from './panels/DrawerPanelQuiz.vue'
import DrawerPanelPoll          from './panels/DrawerPanelPoll.vue'
import DrawerPanelTabs          from './panels/DrawerPanelTabs.vue'
import DrawerPanelAccordion     from './panels/DrawerPanelAccordion.vue'
import DrawerPanelTimeline      from './panels/DrawerPanelTimeline.vue'
import DrawerPanelMqttChart     from './panels/DrawerPanelMqttChart.vue'
import DrawerPanelMqttValue     from './panels/DrawerPanelMqttValue.vue'
import DrawerPanelMqttGauge     from './panels/DrawerPanelMqttGauge.vue'
import DrawerPanelSensorFeed    from './panels/DrawerPanelSensorFeed.vue'
import DrawerPanelSimulation    from './panels/DrawerPanelSimulation.vue'
import DrawerPanelCarousel      from './panels/DrawerPanelCarousel.vue'
import DrawerPanelFlashcardDeck  from './panels/DrawerPanelFlashcardDeck.vue'
import DrawerPanelProcedure      from './panels/DrawerPanelProcedure.vue'
import DrawerPanelImageHotspot      from './panels/DrawerPanelImageHotspot.vue'
import DrawerPanelComparisonTable   from './panels/DrawerPanelComparisonTable.vue'
import DrawerPanelAnnotatedCode     from './panels/DrawerPanelAnnotatedCode.vue'
import DrawerPanelSerialMonitor     from './panels/DrawerPanelSerialMonitor.vue'
import ErrorBoundary                from '@/components/shared/ErrorBoundary.vue'

const builder = useBuilderStore()
const ui = useBuilderUIStore()
const block = computed(() => ui.drawerBlock!)
const { openDrawer } = storeToRefs(ui);

function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Escape') ui.closeDrawer()
}
onMounted(() => document.addEventListener('keydown', onKeydown))
onUnmounted(() => document.removeEventListener('keydown', onKeydown))

const TYPE_LABEL: Record<string, string> = {
  carousel: 'Carousel', flashcard_deck: 'Flashcard Deck', procedure: 'Step-by-Step Procedure', image_hotspot: 'Image Hotspot', comparison_table: 'Comparison Table', annotated_code: 'Annotated Code', serial_monitor: 'Serial Monitor',
  hero: 'Hero', section_heading: 'Section Heading', heading: 'Heading',
  paragraph: 'Paragraph', callout: 'Callout', note: 'Note',
  image: 'Image', video: 'Video', code_block: 'Code Block',
  table: 'Table', pdf_viewer: 'PDF Viewer', download: 'Download',
  button: 'Button', math_equation: 'Math Equation', mermaid: 'Mermaid Diagram',
  html_embed: 'HTML Embed', quiz: 'Quiz', poll: 'Poll',
  tabs: 'Tabs', accordion: 'Accordion', timeline: 'Timeline',
  mqtt_chart: 'MQTT Chart', mqtt_value: 'MQTT Value', mqtt_gauge: 'MQTT Gauge',
  sensor_feed: 'Sensor Feed',
  sim_electronics: 'Electronics Sim', sim_physics: 'Physics Sim',
  sim_embedded: 'Embedded Sim', sim_signal: 'Signal Sim',
  sim_weather: 'Weather Sim', sim_control: 'Control Sim',
}

const SIM_TYPES = new Set([
  'sim_electronics', 'sim_physics', 'sim_embedded',
  'sim_signal', 'sim_weather', 'sim_control',
])
</script>

<template>
  <VNavigationDrawer
    location="right"
    temporary
    :model-value="ui.openDrawer"
    :width="400"
    color="white"
    class="border-l border-gray-200"
    @update:model-value="v => { if (!v) ui.closeDrawer() }"
  >
    <div v-if="openDrawer && ui.previewMode === 'edit'" class="flex flex-col min-h-full">

      <!-- Header -->
      <div class="sticky top-0 z-10 bg-white px-4 py-3 border-b border-gray-100 flex items-center justify-between">
        <div class="min-w-0">
          <p class="text-[10px] font-semibold text-gray-400 uppercase tracking-wider">Properties</p>
          <p class="text-sm font-semibold text-gray-800 mt-0.5 truncate">
            {{ TYPE_LABEL[block.type] ?? block.type.replace(/_/g, ' ') }}
          </p>
        </div>
        <div class="flex items-center gap-1 shrink-0">
          <button
            class="w-7 h-7 rounded-lg flex items-center justify-center text-gray-400 hover:bg-gray-100 transition-colors"
            title="Toggle visibility"
            @click="builder.toggleVisible(block.id)"
          >
            <AppIcon :icon="block.visible ? 'visibility' : 'visibility_off'" class="text-[16px]" />
          </button>
          <button
            class="w-7 h-7 rounded-lg flex items-center justify-center text-red-400 hover:bg-red-50 transition-colors"
            title="Delete block"
            @click="builder.removeBlock(block.id)"
          >
            <AppIcon icon="delete" class="text-[16px]" />
          </button>
          <button
            class="w-7 h-7 rounded-lg flex items-center justify-center text-gray-400 hover:bg-gray-100 transition-colors ml-1"
            title="Close"
            @click="ui.closeDrawer()"
          >
            <AppIcon icon="close" class="text-[18px]" />
          </button>
        </div>
      </div>

      <!-- Grid info -->
      <div class="sticky top-13.25 z-10 px-4 py-1.5 border-b border-gray-100 bg-gray-50 flex items-center gap-4 text-[10px] text-gray-400">
        <span>x:{{ block.grid.x }} y:{{ block.grid.y }}</span>
        <span>w:{{ block.grid.w }} h:{{ block.grid.h }}</span>
        <span class="ml-auto">Order: {{ block.display_order }}</span>
      </div>

      <!-- Panel body routed by block type -->
      <ErrorBoundary>
          <DrawerPanelHero          v-if="block.type === 'hero'"            :block="(block as any)" />
          <DrawerPanelSectionHeading v-else-if="block.type === 'section_heading'" :block="block" />
          <DrawerPanelHeading       v-else-if="block.type === 'heading'"    :block="block" />
          <DrawerPanelParagraph     v-else-if="block.type === 'paragraph'"  :block="block" />
          <DrawerPanelCallout       v-else-if="block.type === 'callout'"    :block="block" />
          <DrawerPanelNote          v-else-if="block.type === 'note'"       :block="block" />
          <DrawerPanelImage         v-else-if="block.type === 'image'"      :block="block" />
          <DrawerPanelVideo         v-else-if="block.type === 'video'"      :block="block" />
          <DrawerPanelCodeBlock     v-else-if="block.type === 'code_block'" :block="block" />
          <DrawerPanelTable         v-else-if="block.type === 'table'"      :block="block" />
          <DrawerPanelPdfViewer     v-else-if="block.type === 'pdf_viewer'" :block="block" />
          <DrawerPanelDownload      v-else-if="block.type === 'download'"   :block="block" />
          <DrawerPanelButton        v-else-if="block.type === 'button'"     :block="block" />
          <DrawerPanelMath          v-else-if="block.type === 'math_equation'" :block="block" />
          <DrawerPanelMermaid       v-else-if="block.type === 'mermaid'"    :block="block" />
          <DrawerPanelHtmlEmbed     v-else-if="block.type === 'html_embed'" :block="block" />
          <DrawerPanelQuiz          v-else-if="block.type === 'quiz'"       :block="block" />
          <DrawerPanelPoll          v-else-if="block.type === 'poll'"       :block="block" />
          <DrawerPanelTabs          v-else-if="block.type === 'tabs'"       :block="block" />
          <DrawerPanelAccordion     v-else-if="block.type === 'accordion'"  :block="block" />
          <DrawerPanelTimeline      v-else-if="block.type === 'timeline'"   :block="block" />
          <DrawerPanelMqttChart     v-else-if="block.type === 'mqtt_chart'" :block="block" />
          <DrawerPanelMqttValue     v-else-if="block.type === 'mqtt_value'" :block="block" />
          <DrawerPanelMqttGauge     v-else-if="block.type === 'mqtt_gauge'" :block="block" />
          <DrawerPanelSensorFeed    v-else-if="block.type === 'sensor_feed'" :block="block" />
          <DrawerPanelSimulation    v-else-if="SIM_TYPES.has(block.type)"   :block="block" />
          <DrawerPanelCarousel      v-else-if="block.type === 'carousel'"       :block="block" />
          <DrawerPanelFlashcardDeck v-else-if="block.type === 'flashcard_deck'" :block="block" />
          <DrawerPanelProcedure     v-else-if="block.type === 'procedure'"      :block="block" />
          <DrawerPanelImageHotspot    v-else-if="block.type === 'image_hotspot'"    :block="block" />
          <DrawerPanelComparisonTable v-else-if="block.type === 'comparison_table'" :block="block" />
          <DrawerPanelAnnotatedCode   v-else-if="block.type === 'annotated_code'"  :block="block" />
          <DrawerPanelSerialMonitor   v-else-if="block.type === 'serial_monitor'"  :block="block" />

          <!-- Fallback for unknown types -->
          <div v-else class="flex-1 flex items-center justify-center p-8 text-center">
            <p class="text-xs text-gray-400 italic">No panel available for "{{ block.type }}".</p>
          </div>
      </ErrorBoundary>

    </div>
  </VNavigationDrawer>
</template>
