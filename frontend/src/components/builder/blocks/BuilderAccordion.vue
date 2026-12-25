<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import { useBuilderUIStore } from '@/stores/builderUI'
import NestedBlock from './parts/NestedBlock.vue'
import AddBlockMenu from './parts/AddBlockMenu.vue'

const props = defineProps<{ block: AnyBlock; preview: boolean }>()

const builder = useBuilderStore()
const ui = useBuilderUIStore()

const p = computed(() => props.block.props as Record<string, any>)
const items = computed(() => p.value.items ?? [])

// Keep all panels open in builder so content is always accessible
const openIds = ref<string[]>(items.value.map((it: any) => it.id))
const pickerItemId = ref<string | null>(null)

const ALLOWED_TYPES = [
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

const DEFAULT_PROPS: Record<string, Record<string, unknown>> = {
  heading: { text: 'New Heading', level: 'h2' },
  paragraph: { text: 'New paragraph.' },
  section_heading: { text: 'New Section', number: '' },
  button: { label: 'Click me', action_type: 'url' },
}

function blocksForItem(itemId: string): AnyBlock[] {
  const item = items.value.find((it: any) => it.id === itemId)
  if (!item) return []
  return (item.blockIds as string[])
    .map((id: string) => props.block.children?.find((c: AnyBlock) => c.id === id))
    .filter(Boolean) as AnyBlock[]
}

function addBlock(itemId: string, type: string) {
  pickerItemId.value = null
  builder.addChildBlock(props.block.id, itemId, type, DEFAULT_PROPS[type] ?? {})
}

function removeChild(childId: string) {
  builder.removeChildBlock(props.block.id, childId)
}

function openDrawer(child: AnyBlock) {
  ui.showDrawer(child)
}

function addItem() {
  const newItem = {
    id: `acc_${Math.random().toString(36).slice(2, 10)}`,
    title: `Item ${items.value.length + 1}`,
    align: 'start',
    blockIds: [],
  }
  builder.updateProp(props.block.id, 'items', [...items.value, newItem])
  openIds.value.push(newItem.id)
}
</script>

<template>
  <div>
    <div
      v-if="!items.length"
      class="rounded-brand border border-dashed border-b-subtle p-6 text-center font-sans"
    >
      <p class="text-[13.5px] text-b-muted">No accordion items yet</p>
      <button v-if="!preview" type="button" class="btn btn-sm mt-3" @click="addItem">
        Add first item
      </button>
    </div>

    <template v-else>
      <VExpansionPanels v-model="openIds" multiple>
        <VExpansionPanel v-for="item in items" :key="item.id" :value="item.id">
          <VExpansionPanelTitle>
            <span class="flex-1 truncate">{{ item.title || 'Untitled' }}</span>
          </VExpansionPanelTitle>
          <VExpansionPanelText>
            <div class="space-y-3 py-1">
              <NestedBlock
                v-for="child in blocksForItem(item.id)"
                :key="child.id"
                :child="child"
                :preview="preview"
                @edit="openDrawer(child)"
                @remove="removeChild(child.id)"
              />
              <p
                v-if="!blocksForItem(item.id).length"
                class="py-4 text-center font-sans text-[13px] text-b-muted"
              >
                Add a block below
              </p>
              <AddBlockMenu
                v-if="!preview"
                :model-value="pickerItemId === item.id"
                :types="ALLOWED_TYPES"
                @update:model-value="v => (pickerItemId = v ? item.id : null)"
                @add="type => addBlock(item.id, type)"
              />
            </div>
          </VExpansionPanelText>
        </VExpansionPanel>
      </VExpansionPanels>

      <button v-if="!preview" type="button" class="add-row mt-2 font-sans" @click="addItem">
        <AppIcon icon="add" size="16" />Add item
      </button>
    </template>
  </div>
</template>
