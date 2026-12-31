<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { useFocusReturn } from '@/composables/useFocusReturn'
import { useBuilderStore } from '@/stores/builder'
import { useBuilderUIStore } from '@/stores/builderUI'
import { storeToRefs } from 'pinia'
import DrawerPanelHero from './panels/DrawerPanelHero.vue'
import DrawerPanelSectionHeading from './panels/DrawerPanelSectionHeading.vue'
import DrawerPanelHeading from './panels/DrawerPanelHeading.vue'
import DrawerPanelParagraph from './panels/DrawerPanelParagraph.vue'
import DrawerPanelCallout from './panels/DrawerPanelCallout.vue'
import DrawerPanelNote from './panels/DrawerPanelNote.vue'
import DrawerPanelImage from './panels/DrawerPanelImage.vue'
import DrawerPanelVideo from './panels/DrawerPanelVideo.vue'
import DrawerPanelCodeBlock from './panels/DrawerPanelCodeBlock.vue'
import DrawerPanelTable from './panels/DrawerPanelTable.vue'
import DrawerPanelPdfViewer from './panels/DrawerPanelPdfViewer.vue'
import DrawerPanelDownload from './panels/DrawerPanelDownload.vue'
import DrawerPanelButton from './panels/DrawerPanelButton.vue'
import DrawerPanelMath from './panels/DrawerPanelMath.vue'
import DrawerPanelMermaid from './panels/DrawerPanelMermaid.vue'
import DrawerPanelHtmlEmbed from './panels/DrawerPanelHtmlEmbed.vue'
import DrawerPanelQuiz from './panels/DrawerPanelQuiz.vue'
import DrawerPanelPoll from './panels/DrawerPanelPoll.vue'
import DrawerPanelTabs from './panels/DrawerPanelTabs.vue'
import DrawerPanelAccordion from './panels/DrawerPanelAccordion.vue'
import DrawerPanelTimeline from './panels/DrawerPanelTimeline.vue'
import DrawerPanelMqttChart from './panels/DrawerPanelMqttChart.vue'
import DrawerPanelMqttValue from './panels/DrawerPanelMqttValue.vue'
import DrawerPanelMqttGauge from './panels/DrawerPanelMqttGauge.vue'
import DrawerPanelSensorFeed from './panels/DrawerPanelSensorFeed.vue'
import DrawerPanelSimulation from './panels/DrawerPanelSimulation.vue'
import DrawerPanelCarousel from './panels/DrawerPanelCarousel.vue'
import DrawerPanelFlashcardDeck from './panels/DrawerPanelFlashcardDeck.vue'
import DrawerPanelProcedure from './panels/DrawerPanelProcedure.vue'
import DrawerPanelImageHotspot from './panels/DrawerPanelImageHotspot.vue'
import DrawerPanelComparisonTable from './panels/DrawerPanelComparisonTable.vue'
import DrawerPanelAnnotatedCode from './panels/DrawerPanelAnnotatedCode.vue'
import DrawerPanelSerialMonitor from './panels/DrawerPanelSerialMonitor.vue'
import LookRow from './panels/parts/LookRow.vue'
import { hasLook } from '@/utils/blockLook'
import type { AnyBlock } from '@/types/tutorial'
import ErrorBoundary from '@/components/shared/ErrorBoundary.vue'
import './inspector.css'

const builder = useBuilderStore()
const ui = useBuilderUIStore()
const block = computed(() => ui.drawerBlock!)
const { openDrawer } = storeToRefs(ui)

const place = computed(() => {
  const order = [...builder.pageTree.layout].sort((a, b) => a.display_order - b.display_order)
  const at = order.findIndex(b => b.id === block.value.id)
  if (at >= 0) return `Block ${at + 1} of ${order.length}`
  const around = order.find(b => findChild(b.children, block.value.id))
  return around ? `Inside ${typeLabel(around.type)}` : ''
})
function findChild(children: AnyBlock[] | undefined, id: string): boolean {
  return !!children?.some(c => c.id === id || findChild(c.children as AnyBlock[], id))
}

// The keyboard goes into the settings when they open, and back when they close.
useFocusReturn(openDrawer)
const heading = ref<HTMLElement | null>(null)
watch(openDrawer, async isOpen => {
  if (!isOpen) return
  await nextTick()
  heading.value?.focus({ preventScroll: true })
})

// Escape closes the settings, unless it is for a list or picker open on top:
// asked in the capture phase, before that one hears the key and is gone.
function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Escape' && !document.querySelector('.v-overlay--active')) ui.closeDrawer()
}
onMounted(() => document.addEventListener('keydown', onKeydown, true))
onUnmounted(() => document.removeEventListener('keydown', onKeydown, true))

// Every field in the settings, unless it says otherwise
const field = { density: 'compact', hideDetails: true }
const DEFAULTS = {
  VTextField: field,
  VTextarea: field,
  VSelect: field,
  VAutocomplete: field,
  VCombobox: field,
  VNumberInput: { ...field, controlVariant: 'stacked' },
  VSwitch: { ...field, color: 'primary', inset: true },
  VSlider: { ...field, color: 'primary', thumbSize: 14, trackSize: 3 },
  VTabs: { density: 'compact', color: 'primary' },
  VExpansionPanels: { variant: 'accordion', flat: true, rounded: 0 },
  VBtnToggle: { density: 'compact', rounded: 'brand' },
}

const typeLabel = (type: string) => TYPE_LABEL[type] ?? type.replace(/_/g, ' ')
const TYPE_LABEL: Record<string, string> = {
  carousel: 'Carousel',
  flashcard_deck: 'Flashcard Deck',
  procedure: 'Step-by-Step Procedure',
  image_hotspot: 'Image Hotspot',
  comparison_table: 'Comparison Table',
  annotated_code: 'Annotated Code',
  serial_monitor: 'Serial Monitor',
  hero: 'Hero',
  section_heading: 'Section Heading',
  heading: 'Heading',
  paragraph: 'Paragraph',
  callout: 'Callout',
  note: 'Note',
  image: 'Image',
  video: 'Video',
  code_block: 'Code Block',
  table: 'Table',
  pdf_viewer: 'PDF Viewer',
  download: 'Download',
  button: 'Button',
  math_equation: 'Math Equation',
  mermaid: 'Mermaid Diagram',
  html_embed: 'HTML Embed',
  quiz: 'Quiz',
  poll: 'Poll',
  tabs: 'Tabs',
  accordion: 'Accordion',
  timeline: 'Timeline',
  mqtt_chart: 'MQTT Chart',
  mqtt_value: 'MQTT Value',
  mqtt_gauge: 'MQTT Gauge',
  sensor_feed: 'Sensor Feed',
  sim_electronics: 'Electronics Sim',
  sim_physics: 'Physics Sim',
  sim_embedded: 'Embedded Sim',
  sim_signal: 'Signal Sim',
  sim_weather: 'Weather Sim',
  sim_control: 'Control Sim',
}

const SIM_TYPES = new Set([
  'sim_electronics',
  'sim_physics',
  'sim_embedded',
  'sim_signal',
  'sim_weather',
  'sim_control',
])
</script>

<template>
  <VNavigationDrawer
    location="right"
    temporary
    tag="section"
    role="dialog"
    aria-modal="true"
    retain-focus
    aria-labelledby="block-settings-title"
    :model-value="ui.openDrawer"
    :width="400"
    color="surface"
    class="border-l border-l-border"
    @update:model-value="
      v => {
        if (!v) ui.closeDrawer()
      }
    "
  >
    <VDefaultsProvider v-if="openDrawer && ui.previewMode === 'edit'" :defaults="DEFAULTS">
      <div class="inspector min-h-full">
        <header
          class="sticky top-0 z-10 flex items-center gap-1 border-b border-b-border bg-b-card py-2 pl-4 pr-2"
        >
          <div class="mr-auto min-w-0">
            <h2
              id="block-settings-title"
              ref="heading"
              tabindex="-1"
              class="truncate text-[15px] font-semibold leading-5 outline-none"
            >
              {{ typeLabel(block.type) }}
              <span class="sr-only">settings</span>
            </h2>
            <p class="truncate text-[12px] text-b-muted">
              <span>Properties</span>
              · <span>{{ place }}</span>
            </p>
          </div>
          <button
            type="button"
            class="btn-icon"
            title="Toggle visibility"
            :aria-pressed="!block.visible"
            @click="builder.toggleVisible(block.id)"
          >
            <AppIcon :icon="block.visible ? 'visibility' : 'visibility_off'" size="18" />
          </button>
          <button
            type="button"
            class="btn-icon hover:!text-st-danger"
            title="Delete block"
            @click="builder.removeBlock(block.id)"
          >
            <AppIcon icon="delete" size="18" />
          </button>
          <button type="button" class="btn-icon" title="Close" @click="ui.closeDrawer()">
            <AppIcon icon="close" size="20" />
          </button>
        </header>
        <LookRow v-if="hasLook(block.type)" :block="block" />

        <!-- Panel body routed by block type -->
        <ErrorBoundary :key="`${block.id}:${ui.drawerRefreshes}`">
          <DrawerPanelHero v-if="block.type === 'hero'" :block="block as any" />
          <DrawerPanelSectionHeading v-else-if="block.type === 'section_heading'" :block="block" />
          <DrawerPanelHeading v-else-if="block.type === 'heading'" :block="block" />
          <DrawerPanelParagraph v-else-if="block.type === 'paragraph'" :block="block" />
          <DrawerPanelCallout v-else-if="block.type === 'callout'" :block="block" />
          <DrawerPanelNote v-else-if="block.type === 'note'" :block="block" />
          <DrawerPanelImage v-else-if="block.type === 'image'" :block="block" />
          <DrawerPanelVideo v-else-if="block.type === 'video'" :block="block" />
          <DrawerPanelCodeBlock v-else-if="block.type === 'code_block'" :block="block" />
          <DrawerPanelTable v-else-if="block.type === 'table'" :block="block" />
          <DrawerPanelPdfViewer v-else-if="block.type === 'pdf_viewer'" :block="block" />
          <DrawerPanelDownload v-else-if="block.type === 'download'" :block="block" />
          <DrawerPanelButton v-else-if="block.type === 'button'" :block="block" />
          <DrawerPanelMath v-else-if="block.type === 'math_equation'" :block="block" />
          <DrawerPanelMermaid v-else-if="block.type === 'mermaid'" :block="block" />
          <DrawerPanelHtmlEmbed v-else-if="block.type === 'html_embed'" :block="block" />
          <DrawerPanelQuiz v-else-if="block.type === 'quiz'" :block="block" />
          <DrawerPanelPoll v-else-if="block.type === 'poll'" :block="block" />
          <DrawerPanelTabs v-else-if="block.type === 'tabs'" :block="block" />
          <DrawerPanelAccordion v-else-if="block.type === 'accordion'" :block="block" />
          <DrawerPanelTimeline v-else-if="block.type === 'timeline'" :block="block" />
          <DrawerPanelMqttChart v-else-if="block.type === 'mqtt_chart'" :block="block" />
          <DrawerPanelMqttValue v-else-if="block.type === 'mqtt_value'" :block="block" />
          <DrawerPanelMqttGauge v-else-if="block.type === 'mqtt_gauge'" :block="block" />
          <DrawerPanelSensorFeed v-else-if="block.type === 'sensor_feed'" :block="block" />
          <DrawerPanelSimulation v-else-if="SIM_TYPES.has(block.type)" :block="block" />
          <DrawerPanelCarousel v-else-if="block.type === 'carousel'" :block="block" />
          <DrawerPanelFlashcardDeck v-else-if="block.type === 'flashcard_deck'" :block="block" />
          <DrawerPanelProcedure v-else-if="block.type === 'procedure'" :block="block" />
          <DrawerPanelImageHotspot v-else-if="block.type === 'image_hotspot'" :block="block" />
          <DrawerPanelComparisonTable
            v-else-if="block.type === 'comparison_table'"
            :block="block"
          />
          <DrawerPanelAnnotatedCode v-else-if="block.type === 'annotated_code'" :block="block" />
          <DrawerPanelSerialMonitor v-else-if="block.type === 'serial_monitor'" :block="block" />

          <!-- Fallback for unknown types -->
          <div v-else class="flex-1 flex items-center justify-center p-8 text-center">
            <p class="text-[13.5px] text-b-muted">No panel available for "{{ block.type }}".</p>
          </div>
        </ErrorBoundary>
      </div>
    </VDefaultsProvider>
  </VNavigationDrawer>
</template>
