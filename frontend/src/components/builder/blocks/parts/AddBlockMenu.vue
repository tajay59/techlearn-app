<script setup lang="ts">
// "Add block" inside a tab or an accordion item, with the list of block types.
const TYPES = [
  { type: 'heading', label: 'Heading', icon: 'title' },
  { type: 'paragraph', label: 'Paragraph', icon: 'notes' },
  { type: 'section_heading', label: 'Section', icon: 'subject' },
  { type: 'callout', label: 'Callout', icon: 'info' },
  { type: 'note', label: 'Note', icon: 'sticky_note_2' },
  { type: 'image', label: 'Image', icon: 'image' },
  { type: 'video', label: 'Video', icon: 'play_circle' },
  { type: 'button', label: 'Button', icon: 'smart_button' },
  { type: 'code_block', label: 'Code', icon: 'code' },
  { type: 'table', label: 'Table', icon: 'table_chart' },
  { type: 'pdf_viewer', label: 'PDF', icon: 'picture_as_pdf' },
  { type: 'download', label: 'Download', icon: 'download' },
  { type: 'carousel', label: 'Carousel', icon: 'view_carousel' },
  { type: 'accordion', label: 'Accordion', icon: 'expand' },
  { type: 'timeline', label: 'Timeline', icon: 'timeline' },
  { type: 'mermaid', label: 'Diagram', icon: 'account_tree' },
  { type: 'math_equation', label: 'Math', icon: 'functions' },
  { type: 'html_embed', label: 'HTML Embed', icon: 'html' },
  { type: 'hero', label: 'Hero', icon: 'panorama' },
]

const open = defineModel<boolean>({ required: true })
const emit = defineEmits<{ add: [type: string] }>()
</script>

<template>
  <VMenu v-model="open" :close-on-content-click="false" location="bottom start">
    <template #activator="{ props: menuProps }">
      <button v-bind="menuProps" type="button" class="add-row font-sans">
        <AppIcon icon="add" size="16" />Add block
      </button>
    </template>
    <VCard class="p-3 !text-b-ink" width="340">
      <p class="px-1 pb-2 text-[13px] font-semibold">Choose block type</p>
      <div class="grid grid-cols-3 gap-1">
        <button
          v-for="bt in TYPES"
          :key="bt.type"
          type="button"
          class="flex cursor-pointer flex-col items-center gap-1 rounded-brand px-1 py-2 text-center text-[12px] leading-tight text-b-ink2 hover:bg-b-surface2 hover:text-b-ink"
          @click="emit('add', bt.type)"
        >
          <AppIcon :icon="bt.icon" size="20" class="text-b-muted" />
          {{ bt.label }}
        </button>
      </div>
    </VCard>
  </VMenu>
</template>
