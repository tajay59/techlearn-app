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
  svg: string
  defaultProps?: Record<string, unknown>
  defaultGrid?: { w: number; h: number }
}

interface PaletteGroup {
  label: string
  items: ComponentDef[]
}

// All SVGs sourced from Iconify (Material Symbols / Lucide / Tabler)
const SVG: Record<string, string> = {
  // Content
  hero: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/><path d="M2 8h20"/></svg>`,
  section_heading: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18M3 12h12M3 18h8"/><circle cx="20" cy="18" r="2"/><path d="M20 16v-4"/></svg>`,
  heading: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M4 12h16M4 6v12M20 6v12"/></svg>`,
  paragraph: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18M3 10h18M3 14h12M3 18h8"/></svg>`,
  callout: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/></svg>`,
  note: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>`,
  image: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/></svg>`,
  video: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><polygon points="23 7 16 12 23 17 23 7"/><rect x="1" y="5" width="15" height="14" rx="2"/></svg>`,
  table: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M3 15h18M9 3v18M15 3v18"/></svg>`,
  pdf_viewer: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><path d="M9 13h1a2 2 0 0 1 0 4H9v-4zm5 0h2m-2 2h1.5"/></svg>`,
  download: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>`,
  carousel: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="4" width="14" height="16" rx="2"/><path d="M1 8h2m18 0h2M1 16h2m18 0h2"/><circle cx="12" cy="20.5" r=".5" fill="currentColor"/><circle cx="9" cy="20.5" r=".5" fill="currentColor"/><circle cx="15" cy="20.5" r=".5" fill="currentColor"/></svg>`,

  // Technical
  code_block: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>`,
  annotated_code: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/><line x1="13" y1="3" x2="13" y2="21" stroke-dasharray="2 2"/></svg>`,
  serial_monitor: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="4" width="20" height="16" rx="2"/><path d="M6 9l4 3-4 3M13 15h5"/></svg>`,
  mermaid: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="6" height="4" rx="1"/><rect x="15" y="10" width="6" height="4" rx="1"/><rect x="3" y="17" width="6" height="4" rx="1"/><path d="M9 5h3a3 3 0 0 1 3 3v4M9 19h3a3 3 0 0 0 3-3v-2"/></svg>`,
  math_equation: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="18" x2="21" y2="18"/><path d="M10 3l4 18M6 9l12 6M6 15l12-6"/></svg>`,
  html_embed: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>`,

  // Interactive
  quiz: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>`,
  poll: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/><line x1="3" y1="20" x2="21" y2="20"/></svg>`,
  image_hotspot: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><circle cx="15" cy="14" r="2"/><path d="M15 12v-1M15 16v-1M13 14h-1M17 14h1"/></svg>`,
  comparison_table: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M12 3v18M3 9h18M3 15h18"/><polyline points="9 11 7 13 9 15" stroke-width="1.5"/><polyline points="15 11 17 13 15 15" stroke-width="1.5"/></svg>`,
  flashcard_deck: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="7" width="16" height="13" rx="2"/><path d="M22 5H8"/><path d="M20 3H6"/><path d="M10 12l4 2-4 2v-4z" fill="currentColor" stroke="none"/></svg>`,
  procedure: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M9 11l3 3 3-3"/><rect x="5" y="3" width="14" height="4" rx="1"/><rect x="5" y="10" width="14" height="4" rx="1"/><rect x="5" y="17" width="14" height="4" rx="1"/></svg>`,
  tabs: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M3 9h4V5H3v4zM9 9h4V5H9v4z"/><rect x="3" y="9" width="18" height="12" rx="1"/></svg>`,
  accordion: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="5" rx="1"/><polyline points="9 7 12 10 15 7"/><rect x="3" y="12" width="18" height="3" rx="1" opacity=".4"/><rect x="3" y="18" width="18" height="3" rx="1" opacity=".4"/></svg>`,
  timeline: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="2" x2="12" y2="22"/><circle cx="12" cy="6" r="2" fill="currentColor" stroke="none"/><circle cx="12" cy="12" r="2" fill="currentColor" stroke="none"/><circle cx="12" cy="18" r="2" fill="currentColor" stroke="none"/><line x1="14" y1="6" x2="20" y2="6"/><line x1="14" y1="12" x2="20" y2="12"/><line x1="4" y1="18" x2="10" y2="18"/></svg>`,
  button: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="8" width="18" height="8" rx="4"/><path d="M8 12h8"/></svg>`,

  // MQTT
  mqtt_chart: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>`,
  mqtt_value: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83"/><circle cx="12" cy="12" r="4"/></svg>`,
  mqtt_gauge: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22C6.48 22 2 17.52 2 12S6.48 2 12 2s10 4.48 10 10"/><path d="M12 6v2M6 12H4M8.46 8.46 7.05 7.05"/><path d="M12 12l3-4" stroke-linecap="round"/><circle cx="12" cy="12" r="1.5" fill="currentColor" stroke="none"/><path d="M17 17l5 5" stroke-width="2"/></svg>`,
  sensor_feed: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M5.64 5.64a9 9 0 0 0 0 12.73M18.36 5.64a9 9 0 0 1 0 12.73"/><path d="M8.46 8.46a5 5 0 0 0 0 7.07M15.54 8.46a5 5 0 0 1 0 7.07"/><circle cx="12" cy="12" r="1.5" fill="currentColor" stroke="none"/></svg>`,
}

const groups: PaletteGroup[] = [
  {
    label: 'Content',
    items: [
      {
        type: 'hero',
        label: 'Hero',
        svg: SVG.hero,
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
        svg: SVG.section_heading,
        defaultGrid: { w: 12, h: 1 },
        defaultProps: { number: '01', text: 'Section title', level: 'h2' },
      },
      {
        type: 'heading',
        label: 'Heading',
        svg: SVG.heading,
        defaultGrid: { w: 12, h: 1 },
        defaultProps: { text: 'Heading', level: 'h2', alignment: 'left' },
      },
      {
        type: 'paragraph',
        label: 'Paragraph',
        svg: SVG.paragraph,
        defaultGrid: { w: 12, h: 2 },
        defaultProps: { text: 'Your paragraph text here…', alignment: 'left' },
      },
      {
        type: 'callout',
        label: 'Callout',
        svg: SVG.callout,
        defaultGrid: { w: 12, h: 2 },
        defaultProps: { variant: 'note', header: 'NOTE', body: 'Add your note here.' },
      },
      {
        type: 'note',
        label: 'Note',
        svg: SVG.note,
        defaultGrid: { w: 12, h: 2 },
        defaultProps: { variant: 'note', badge: 'NOTE', subtitle: '', body: 'Add your note here.' },
      },
      {
        type: 'image',
        label: 'Image',
        svg: SVG.image,
        defaultGrid: { w: 6, h: 4 },
        defaultProps: { asset_id: null, alt: '', fit: 'cover', caption: '' },
      },
      {
        type: 'video',
        label: 'Video',
        svg: SVG.video,
        defaultGrid: { w: 8, h: 5 },
        defaultProps: { source_type: 'external', embed_url: '', controls: true },
      },
      {
        type: 'table',
        label: 'Table',
        svg: SVG.table,
        defaultGrid: { w: 12, h: 4 },
        defaultProps: { columns: [], rows: [], sortable: true },
      },
      {
        type: 'pdf_viewer',
        label: 'PDF Viewer',
        svg: SVG.pdf_viewer,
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
        svg: SVG.download,
        defaultGrid: { w: 4, h: 1 },
        defaultProps: { asset_id: null, label: 'Download', description: '' },
      },
      {
        type: 'carousel',
        label: 'Carousel',
        svg: SVG.carousel,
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
        svg: SVG.code_block,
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
        svg: SVG.annotated_code,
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
        svg: SVG.serial_monitor,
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
        svg: SVG.mermaid,
        defaultGrid: { w: 10, h: 5 },
        defaultProps: { diagram_source: 'graph TD\n  A --> B' },
      },
      {
        type: 'math_equation',
        label: 'Equation',
        svg: SVG.math_equation,
        defaultGrid: { w: 8, h: 2 },
        defaultProps: { latex_source: 'E = mc^2', display_mode: true },
      },
      {
        type: 'html_embed',
        label: 'HTML Embed',
        svg: SVG.html_embed,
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
        svg: SVG.quiz,
        defaultGrid: { w: 10, h: 6 },
        defaultProps: { questions: [], pass_score: 70, show_answers: true, retry: true },
      },
      {
        type: 'poll',
        label: 'Poll',
        svg: SVG.poll,
        defaultGrid: { w: 6, h: 4 },
        defaultProps: { question: '', options: [], show_results_after: true },
      },
      {
        type: 'image_hotspot',
        label: 'Image Hotspot',
        svg: SVG.image_hotspot,
        defaultGrid: { w: 8, h: 10 },
        defaultProps: { pins: [], pin_style: 'dot', tooltip_side: 'auto' },
      },
      {
        type: 'comparison_table',
        label: 'Comparison Table',
        svg: SVG.comparison_table,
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
        svg: SVG.flashcard_deck,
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
        svg: SVG.procedure,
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
        svg: SVG.tabs,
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
        svg: SVG.accordion,
        defaultGrid: { w: 10, h: 4 },
        defaultProps: { items: [], multiple: true, default_open: [] },
      },
      {
        type: 'timeline',
        label: 'Timeline',
        svg: SVG.timeline,
        defaultGrid: { w: 10, h: 6 },
        defaultProps: { events: [], card_style: 'plain' },
      },
      {
        type: 'button',
        label: 'Button',
        svg: SVG.button,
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
        svg: SVG.mqtt_chart,
        defaultGrid: { w: 6, h: 5 },
        defaultProps: { broker_id: '', topic: '', qos: 1, chart_type: 'line', window_seconds: 60 },
      },
      {
        type: 'mqtt_value',
        label: 'MQTT Value',
        svg: SVG.mqtt_value,
        defaultGrid: { w: 3, h: 2 },
        defaultProps: { broker_id: '', topic: '', label: '', unit: '', decimal_places: 2 },
      },
      {
        type: 'mqtt_gauge',
        label: 'MQTT Gauge',
        svg: SVG.mqtt_gauge,
        defaultGrid: { w: 3, h: 3 },
        defaultProps: { broker_id: '', topic: '', min: 0, max: 100, label: '' },
      },
      {
        type: 'sensor_feed',
        label: 'Sensor Feed',
        svg: SVG.sensor_feed,
        defaultGrid: { w: 6, h: 4 },
        defaultProps: { broker_id: '', topics: [], display_mode: 'table' },
      },
    ],
  },
]

const openGroups = ref<string[]>(groups.map(g => g.label))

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
    :width="250"
    color="white"
    class="border-r border-gray-200"
  >
    <!-- Header -->
    <div class="px-4 py-2.5 border-b border-gray-100 shrink-0">
      <p class="text-xs font-semibold text-gray-400 uppercase tracking-wider">Components</p>
    </div>

    <!-- Grouped list -->
    <VList v-model:opened="openGroups" density="compact" nav class="py-1">
      <VListGroup v-for="group in groups" :key="group.label" :value="group.label">
        <template #activator="{ props: activatorProps }">
          <VListItem
            v-bind="activatorProps"
            :title="group.label"
            class="text-xs font-semibold text-gray-500 uppercase tracking-wider"
          />
        </template>

        <VListItem
          v-for="item in group.items"
          :key="item.type"
          :title="item.label"
          density="compact"
          rounded="lg"
          class="text-sm"
          @click="addBlock(item)"
        >
          <template #prepend>
            <span
              class="w-4.5 h-4.5 text-gray-400 mr-1 shrink-0 flex items-center justify-center"
              v-html="item.svg"
            />
          </template>
        </VListItem>
      </VListGroup>
    </VList>
  </VNavigationDrawer>
</template>
