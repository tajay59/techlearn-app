<script setup lang="ts">
import { ref } from 'vue'
import { useBuilderUIStore } from '@/stores/builderUI'
import { storeToRefs } from 'pinia'

const ui = useBuilderUIStore()
const { componentDrawer } = storeToRefs(ui)

const emit = defineEmits<{
  (e: 'add-block', type: string, defaultProps: Record<string, unknown>): void
}>()

interface ComponentDef {
  type: string
  label: string
  icon: string
  defaultProps?: Record<string, unknown>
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
        defaultProps: {
          title: 'Hero Title',
          subtitle: 'Subtitle text',
          subtitleVisible: true,
          ctaVisible: true,
          cta_label: 'Get started',
        },
      },
      {
        type: 'section_heading',
        label: 'Section Heading',
        icon: 'format-list-numbered-outline',
        defaultGrid: { w: 12, h: 1 },
        defaultProps: { number: '01', text: 'Section title', level: 'h2' },
      },
      {
        type: 'heading',
        label: 'Heading',
        icon: 'title-outline',
        defaultGrid: { w: 12, h: 1 },
        defaultProps: { text: 'Heading', level: 'h2', alignment: 'left' },
      },
      {
        type: 'paragraph',
        label: 'Paragraph',
        icon: 'notes-outline',
        defaultGrid: { w: 12, h: 2 },
        defaultProps: { text: 'Your paragraph text here…', alignment: 'left' },
      },
      {
        type: 'callout',
        label: 'Callout',
        icon: 'info-outline',
        defaultGrid: { w: 12, h: 2 },
        defaultProps: { variant: 'note', header: 'NOTE', body: 'Add your note here.' },
      },
      {
        type: 'note',
        label: 'Note',
        icon: 'sticky-note-2-outline',
        defaultGrid: { w: 12, h: 2 },
        defaultProps: { variant: 'note', badge: 'NOTE', subtitle: '', body: 'Add your note here.' },
      },
      {
        type: 'image',
        label: 'Image',
        icon: 'image-outline',
        defaultGrid: { w: 6, h: 4 },
        defaultProps: { asset_id: null, alt: '', fit: 'cover', caption: '' },
      },
      {
        type: 'video',
        label: 'Video',
        icon: 'videocam-outline',
        defaultGrid: { w: 8, h: 5 },
        defaultProps: { source_type: 'external', embed_url: '', controls: true },
      },
      {
        type: 'table',
        label: 'Table',
        icon: 'table-outline',
        defaultGrid: { w: 12, h: 4 },
        defaultProps: { columns: [], rows: [], sortable: true },
      },
      {
        type: 'pdf_viewer',
        label: 'PDF Viewer',
        icon: 'picture-as-pdf-outline',
        defaultGrid: { w: 8, h: 6 },
        defaultProps: {
          asset_id: null,
          initial_page: 1,
          zoom: 100,
          show_toolbar: true,
          allow_download: true,
        },
      },
      {
        type: 'download',
        label: 'Download',
        icon: 'download-outline',
        defaultGrid: { w: 4, h: 1 },
        defaultProps: { asset_id: null, label: 'Download', description: '' },
      },
      {
        type: 'carousel',
        label: 'Carousel',
        icon: 'view-carousel-outline',
        defaultGrid: { w: 10, h: 5 },
        defaultProps: {
          slides: [],
          direction: 'horizontal',
          carouselHeight: '400px',
          showArrows: true,
          showDelimiters: true,
          progressBar: false,
          cycle: false,
          interval: 3000,
        },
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
        defaultProps: {
          language: 'python',
          code: '',
          filename: '',
          line_numbers: true,
          copy_button: true,
          theme: 'dark-plus',
          highlight_lines: [],
          line_height: 1.65,
        },
      },
      {
        type: 'annotated_code',
        label: 'Annotated Code',
        icon: 'code-blocks-outline',
        defaultGrid: { w: 12, h: 6 },
        defaultProps: {
          language: 'python',
          code: '',
          filename: '',
          theme: 'dark-plus',
          line_numbers: true,
          annotations: [],
          annotation_style: 'sidebar',
          line_height: 1.65,
        },
      },
      {
        type: 'serial_monitor',
        label: 'Serial Monitor',
        icon: 'terminal-outline',
        defaultGrid: { w: 8, h: 5 },
        defaultProps: {
          lines: [],
          baud_rate: 9600,
          char_delay_ms: 18,
          line_delay_ms: 80,
          typewriter: true,
          cursor_style: 'block',
          loop: false,
          auto_play: false,
          show_toolbar: true,
          height: '300px',
          theme: 'dark',
          font_size: 13,
        },
      },
      {
        type: 'mermaid',
        label: 'Mermaid',
        icon: 'account-tree-outline',
        defaultGrid: { w: 10, h: 5 },
        defaultProps: { diagram_source: 'graph TD\n  A --> B' },
      },
      {
        type: 'math_equation',
        label: 'Equation',
        icon: 'function-outline',
        defaultGrid: { w: 8, h: 2 },
        defaultProps: { latex_source: 'E = mc^2', display_mode: true },
      },
      {
        type: 'html_embed',
        label: 'HTML Embed',
        icon: 'link-outline',
        defaultGrid: { w: 8, h: 5 },
        defaultProps: { html: '', css: '', js: '' },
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
        defaultProps: { questions: [], pass_score: 70, show_answers: true, retry: true },
      },
      {
        type: 'poll',
        label: 'Poll',
        icon: 'ballot-outline',
        defaultGrid: { w: 6, h: 4 },
        defaultProps: { question: '', options: [], show_results_after: true },
      },
      {
        type: 'image_hotspot',
        label: 'Image Hotspot',
        icon: 'ads-click-outline',
        defaultGrid: { w: 8, h: 10 },
        defaultProps: { pins: [], pin_style: 'dot', tooltip_side: 'auto' },
      },
      {
        type: 'comparison_table',
        label: 'Comparison Table',
        icon: 'compare-outline',
        defaultGrid: { w: 12, h: 8 },
        defaultProps: {
          columns: [],
          rows: [],
          show_highlight: true,
          highlight_best_color: '#dcfce7',
          highlight_worst_color: '#fee2e2',
          sticky_label_col: true,
          striped: false,
          show_units: true,
        },
      },
      {
        type: 'flashcard_deck',
        label: 'Flashcard Deck',
        icon: 'cards-outline',
        defaultGrid: { w: 8, h: 7 },
        defaultProps: {
          cards: [],
          title: 'Flashcards',
          shuffle: false,
          show_progress: true,
          show_tags: true,
        },
      },
      {
        type: 'procedure',
        label: 'Step-by-Step',
        icon: 'procedure-outline',
        defaultGrid: { w: 8, h: 8 },
        defaultProps: {
          steps: [],
          title: '',
          numbered: true,
          connector: true,
          allow_check_off: true,
          show_progress: true,
          persist_progress: true,
        },
      },
      {
        type: 'tabs',
        label: 'Tabs',
        icon: 'tabs-outline',
        defaultGrid: { w: 12, h: 6 },
        defaultProps: {
          tabs: [
            {
              id: `tab_${Math.random().toString(36).slice(2, 9)}`,
              label: 'Tab 1',
              align: 'start',
              blockIds: [],
            },
            {
              id: `tab_${Math.random().toString(36).slice(2, 9)}`,
              label: 'Tab 2',
              align: 'start',
              blockIds: [],
            },
          ],
          tab_style: 'underline',
        },
      },
      {
        type: 'accordion',
        label: 'Accordion',
        icon: 'expand-circle-down-outline',
        defaultGrid: { w: 10, h: 4 },
        defaultProps: { items: [], multiple: true, default_open: [] },
      },
      {
        type: 'timeline',
        label: 'Timeline',
        icon: 'timeline-outline',
        defaultGrid: { w: 10, h: 6 },
        defaultProps: { events: [], card_style: 'plain' },
      },
      {
        type: 'button',
        label: 'Button',
        icon: 'smart-button',
        defaultGrid: { w: 3, h: 1 },
        defaultProps: {
          label: 'Click me',
          action_type: 'url',
          variant: 'elevated',
          color: 'primary',
        },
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
        defaultProps: { broker_id: '', topic: '', qos: 1, chart_type: 'line', window_seconds: 60 },
      },
      {
        type: 'mqtt_value',
        label: 'MQTT Value',
        icon: 'numbers-outline',
        defaultGrid: { w: 3, h: 2 },
        defaultProps: { broker_id: '', topic: '', label: '', unit: '', decimal_places: 2 },
      },
      {
        type: 'mqtt_gauge',
        label: 'MQTT Gauge',
        icon: 'speed-outline',
        defaultGrid: { w: 3, h: 3 },
        defaultProps: { broker_id: '', topic: '', min: 0, max: 100, label: '' },
      },
      {
        type: 'sensor_feed',
        label: 'Sensor Feed',
        icon: 'sensors-outline',
        defaultGrid: { w: 6, h: 4 },
        defaultProps: { broker_id: '', topics: [], display_mode: 'table' },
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
  emit('add-block', item.type, item.defaultProps ?? {})
}
</script>

<template>
  <!-- absolute: inside the layout below the top bar, not over the bar -->
  <VNavigationDrawer
    v-model="componentDrawer"
    absolute
    location="left"
    :width="232"
    color="surface"
    class="border-r border-r-border"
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
