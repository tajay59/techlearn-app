<script setup lang="ts">
import { ref } from 'vue'
import { useBuilderUIStore } from '@/stores/builderUI'
import { storeToRefs } from 'pinia'
import { useDisplay } from 'vuetify'
import { blockDefaults } from '@/utils/blockDefaults'

const ui = useBuilderUIStore()
const { componentDrawer } = storeToRefs(ui)
const { mobile } = useDisplay()

const emit = defineEmits<{
  (e: 'add-block', type: string, defaultProps: Record<string, unknown>): void
}>()

interface ComponentDef {
  type: string
  label: string
  icon: string
  defaultGrid?: { w: number; h: number }
}

interface PaletteGroup {
  label: string
  items: ComponentDef[]
}

// All SVGs sourced from Iconify (Material Symbols / Lucide / Tabler)
const groups: PaletteGroup[] = [
  {
    label: 'Content',
    items: [
      {
        type: 'hero',
        label: 'Hero',
        icon: 'web-asset-outline',
        defaultGrid: { w: 12, h: 4 },
      },
      {
        type: 'section_heading',
        label: 'Section Heading',
        icon: 'format-list-numbered-outline',
        defaultGrid: { w: 12, h: 1 },
      },
      {
        type: 'heading',
        label: 'Heading',
        icon: 'title-outline',
        defaultGrid: { w: 12, h: 1 },
      },
      {
        type: 'paragraph',
        label: 'Paragraph',
        icon: 'notes-outline',
        defaultGrid: { w: 12, h: 2 },
      },
      {
        type: 'callout',
        label: 'Callout',
        icon: 'info-outline',
        defaultGrid: { w: 12, h: 2 },
      },
      {
        type: 'note',
        label: 'Note',
        icon: 'sticky-note-2-outline',
        defaultGrid: { w: 12, h: 2 },
      },
      {
        type: 'image',
        label: 'Image',
        icon: 'image-outline',
        defaultGrid: { w: 6, h: 4 },
      },
      {
        type: 'video',
        label: 'Video',
        icon: 'videocam-outline',
        defaultGrid: { w: 8, h: 5 },
      },
      {
        type: 'table',
        label: 'Table',
        icon: 'table-outline',
        defaultGrid: { w: 12, h: 4 },
      },
      {
        type: 'pdf_viewer',
        label: 'PDF Viewer',
        icon: 'picture-as-pdf-outline',
        defaultGrid: { w: 8, h: 6 },
      },
      {
        type: 'download',
        label: 'Download',
        icon: 'download-outline',
        defaultGrid: { w: 4, h: 1 },
      },
      {
        type: 'carousel',
        label: 'Carousel',
        icon: 'view-carousel-outline',
        defaultGrid: { w: 10, h: 5 },
      },
    ],
  },
  {
    label: 'Technical',
    items: [
      {
        type: 'code_block',
        label: 'Code Block',
        icon: 'code-outline',
        defaultGrid: { w: 12, h: 4 },
      },
      {
        type: 'annotated_code',
        label: 'Annotated Code',
        icon: 'code-blocks-outline',
        defaultGrid: { w: 12, h: 6 },
      },
      {
        type: 'serial_monitor',
        label: 'Serial Monitor',
        icon: 'terminal-outline',
        defaultGrid: { w: 8, h: 5 },
      },
      {
        type: 'mermaid',
        label: 'Mermaid',
        icon: 'account-tree-outline',
        defaultGrid: { w: 10, h: 5 },
      },
      {
        type: 'math_equation',
        label: 'Equation',
        icon: 'function-outline',
        defaultGrid: { w: 8, h: 2 },
      },
      {
        type: 'html_embed',
        label: 'HTML Embed',
        icon: 'link-outline',
        defaultGrid: { w: 8, h: 5 },
      },
    ],
  },
  {
    label: 'Interactive',
    items: [
      {
        type: 'quiz',
        label: 'Quiz',
        icon: 'quiz-outline',
        defaultGrid: { w: 10, h: 6 },
      },
      {
        type: 'poll',
        label: 'Poll',
        icon: 'ballot-outline',
        defaultGrid: { w: 6, h: 4 },
      },
      {
        type: 'image_hotspot',
        label: 'Image Hotspot',
        icon: 'ads-click-outline',
        defaultGrid: { w: 8, h: 10 },
      },
      {
        type: 'comparison_table',
        label: 'Comparison Table',
        icon: 'compare-outline',
        defaultGrid: { w: 12, h: 8 },
      },
      {
        type: 'flashcard_deck',
        label: 'Flashcard Deck',
        icon: 'cards-outline',
        defaultGrid: { w: 8, h: 7 },
      },
      {
        type: 'procedure',
        label: 'Step-by-Step',
        icon: 'procedure-outline',
        defaultGrid: { w: 8, h: 8 },
      },
      {
        type: 'tabs',
        label: 'Tabs',
        icon: 'tabs-outline',
        defaultGrid: { w: 12, h: 6 },
      },
      {
        type: 'accordion',
        label: 'Accordion',
        icon: 'expand-circle-down-outline',
        defaultGrid: { w: 10, h: 4 },
      },
      {
        type: 'timeline',
        label: 'Timeline',
        icon: 'timeline-outline',
        defaultGrid: { w: 10, h: 6 },
      },
      {
        type: 'button',
        label: 'Button',
        icon: 'smart-button',
        defaultGrid: { w: 3, h: 1 },
      },
    ],
  },
  {
    label: 'MQTT / Telemetry',
    items: [
      {
        type: 'mqtt_chart',
        label: 'MQTT Chart',
        icon: 'show-chart-outline',
        defaultGrid: { w: 6, h: 5 },
      },
      {
        type: 'mqtt_value',
        label: 'MQTT Value',
        icon: 'numbers-outline',
        defaultGrid: { w: 3, h: 2 },
      },
      {
        type: 'mqtt_gauge',
        label: 'MQTT Gauge',
        icon: 'speed-outline',
        defaultGrid: { w: 3, h: 3 },
      },
      {
        type: 'sensor_feed',
        label: 'Sensor Feed',
        icon: 'sensors-outline',
        defaultGrid: { w: 6, h: 4 },
      },
    ],
  },
]

const closed = ref<string[]>([])
function toggleGroup(label: string) {
  closed.value = closed.value.includes(label)
    ? closed.value.filter(l => l !== label)
    : [...closed.value, label]
}

function addBlock(item: ComponentDef) {
  emit('add-block', item.type, blockDefaults(item.type))
  if (mobile.value) componentDrawer.value = false // it lies over the page there
}
</script>

<template>
  <!-- absolute: inside the layout below the top bar, not over the bar -->
  <VNavigationDrawer
    id="components"
    v-model="componentDrawer"
    absolute
    location="left"
    :width="232"
    color="surface"
    class="border-r border-r-border"
    @keydown.esc="mobile && (componentDrawer = false)"
  >
    <p class="px-4 pb-1 pt-4 text-[13.5px] font-semibold">Components</p>

    <section v-for="group in groups" :key="group.label" class="px-2 pb-2">
      <button
        type="button"
        class="flex h-9 w-full cursor-pointer items-center rounded-brand px-2 text-b-muted hover:text-b-ink"
        :aria-expanded="!closed.includes(group.label)"
        @click="toggleGroup(group.label)"
      >
        <span class="kicker !text-inherit">{{ group.label }}</span>
        <AppIcon
          icon="expand_more"
          size="16"
          class="ml-auto transition-transform"
          :class="closed.includes(group.label) && '-rotate-90'"
        />
      </button>
      <ul v-show="!closed.includes(group.label)">
        <li v-for="item in group.items" :key="item.type">
          <button
            type="button"
            class="flex h-9 w-full cursor-pointer items-center gap-2.5 rounded-brand px-2 text-left text-[13.5px] text-b-ink2 hover:bg-b-surface2 hover:text-b-ink"
            @click="addBlock(item)"
          >
            <AppIcon :icon="item.icon" size="18" class="shrink-0 text-b-muted" />
            {{ item.label }}
          </button>
        </li>
      </ul>
    </section>
  </VNavigationDrawer>
</template>
