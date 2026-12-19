<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import { useBuilderUIStore } from '@/stores/builderUI'
import ViewerBlock from '@/components/viewer/ViewerBlock.vue'

const props = defineProps<{ block: AnyBlock; preview: boolean }>()

const builder = useBuilderStore()
const ui = useBuilderUIStore()

const p = computed(() => props.block.props as Record<string, any>)
const items = computed(() => p.value.items ?? [])

// Keep all panels open in builder so content is always accessible
const openIds = ref<string[]>(items.value.map((it: any) => it.id))
const hoveredId = ref<string | null>(null)
const pickerItemId = ref<string | null>(null)

const ALLOWED_TYPES = [
  { type: 'heading',         label: 'Heading',    icon: 'title' },
  { type: 'paragraph',       label: 'Paragraph',  icon: 'notes' },
  { type: 'section_heading', label: 'Section',    icon: 'subject' },
  { type: 'callout',         label: 'Callout',    icon: 'info' },
  { type: 'note',            label: 'Note',       icon: 'sticky_note_2' },
  { type: 'image',           label: 'Image',      icon: 'image' },
  { type: 'video',           label: 'Video',      icon: 'play_circle' },
  { type: 'button',          label: 'Button',     icon: 'smart_button' },
  { type: 'code_block',      label: 'Code',       icon: 'code' },
  { type: 'table',           label: 'Table',      icon: 'table_chart' },
  { type: 'pdf_viewer',      label: 'PDF',        icon: 'picture_as_pdf' },
  { type: 'download',        label: 'Download',   icon: 'download' },
  { type: 'carousel',        label: 'Carousel',   icon: 'view_carousel' },
  { type: 'accordion',       label: 'Accordion',  icon: 'expand' },
  { type: 'timeline',        label: 'Timeline',   icon: 'timeline' },
  { type: 'mermaid',         label: 'Diagram',    icon: 'account_tree' },
  { type: 'math_equation',   label: 'Math',       icon: 'functions' },
  { type: 'html_embed',      label: 'HTML Embed', icon: 'html' },
  { type: 'hero',            label: 'Hero',       icon: 'panorama' },
]

const DEFAULT_PROPS: Record<string, Record<string, unknown>> = {
  heading:         { text: 'New Heading', level: 'h2' },
  paragraph:       { text: 'New paragraph.' },
  section_heading: { text: 'New Section', number: '' },
  button:          { label: 'Click me', action_type: 'url' },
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
    id:       `acc_${Math.random().toString(36).slice(2, 10)}`,
    title:    `Item ${items.value.length + 1}`,
    align:    'start',
    blockIds: [],
  }
  builder.updateProp(props.block.id, 'items', [...items.value, newItem])
  openIds.value.push(newItem.id)
}
</script>

<template>
  <div>
    <div v-if="!items.length" class="rounded-2xl border border-dashed border-gray-200 p-6 text-center text-gray-400">
      <AppIcon icon="expand" class="text-3xl block mb-1 text-gray-300" />
      <span class="text-xs block mb-3">No accordion items yet</span>
      <button
        v-if="!preview"
        class="px-4 py-1.5 rounded-lg bg-blue-500 text-white text-xs font-medium hover:bg-blue-600 transition-colors"
        @click="addItem"
      >Add first item</button>
    </div>

    <template v-else>
      <VExpansionPanels v-model="openIds" multiple>
        <VExpansionPanel
          v-for="item in items"
          :key="item.id"
          :value="item.id"
        >
          <VExpansionPanelTitle>
            <span class="flex-1 truncate">{{ item.title || 'Untitled' }}</span>
          </VExpansionPanelTitle>

          <VExpansionPanelText>
            <div class="space-y-3 py-1">

              <!-- Nested blocks -->
              <div
                v-for="child in blocksForItem(item.id)"
                :key="child.id"
                class="relative group"
                @mouseenter="hoveredId = child.id"
                @mouseleave="hoveredId = null"
              >
                <ViewerBlock :block="child" :tutorial-id="builder.tutorialId ?? ''" />

                <div
                  v-show="hoveredId === child.id && !preview"
                  class="absolute inset-0 rounded-lg border-2 border-blue-400 pointer-events-none"
                />
                <div
                  v-show="hoveredId === child.id && !preview"
                  class="absolute top-1 right-1 flex gap-1 z-10"
                >
                  <button
                    class="w-6 h-6 flex items-center justify-center rounded bg-blue-500 text-white hover:bg-blue-600 transition-colors shadow"
                    @click.stop="openDrawer(child)"
                  >
                    <AppIcon icon="edit" class="text-[13px]" />
                  </button>
                  <button
                    class="w-6 h-6 flex items-center justify-center rounded bg-red-400 text-white hover:bg-red-600 transition-colors shadow"
                    @click.stop="removeChild(child.id)"
                  >
                    <AppIcon icon="close" class="text-[13px]" />
                  </button>
                </div>
              </div>

              <!-- Empty slot -->
              <div
                v-if="!blocksForItem(item.id).length"
                class="border-2 border-dashed border-gray-200 rounded-xl py-6 text-center text-gray-400"
              >
                <AppIcon icon="add_box" class="text-2xl block mb-1 text-gray-300" />
                <span class="text-xs">Add a block below</span>
              </div>

              <!-- Add block picker -->
              <div v-if="!preview">
                <VMenu
                  :model-value="pickerItemId === item.id"
                  :close-on-content-click="false"
                  location="bottom start"
                  @update:model-value="v => pickerItemId = v ? item.id : null"
                >
                  <template #activator="{ props: menuProps }">
                    <button
                      v-bind="menuProps"
                      class="w-full py-2 rounded-xl border border-dashed border-gray-300 text-xs text-gray-500 hover:border-blue-400 hover:text-blue-600 hover:bg-blue-50 transition-colors flex items-center justify-center gap-1.5"
                    >
                      <AppIcon icon="add" class="text-[14px]" />
                      Add block
                    </button>
                  </template>
                  <VCard class="pa-3" width="320">
                    <div class="text-[11px] text-gray-500 font-semibold mb-2 px-1">Choose block type</div>
                    <div class="grid grid-cols-3 gap-1">
                      <button
                        v-for="bt in ALLOWED_TYPES"
                        :key="bt.type"
                        class="flex flex-col items-center gap-1 p-2 rounded-lg hover:bg-blue-50 hover:text-blue-700 text-gray-600 transition-colors"
                        @click="addBlock(item.id, bt.type)"
                      >
                        <AppIcon :icon="bt.icon" class="text-[18px]" />
                        <span class="text-[10px] font-medium leading-tight text-center">{{ bt.label }}</span>
                      </button>
                    </div>
                  </VCard>
                </VMenu>
              </div>

            </div>
          </VExpansionPanelText>
        </VExpansionPanel>
      </VExpansionPanels>

      <!-- Add item -->
      <button
        v-if="!preview"
        class="mt-2 w-full py-2 rounded-xl border border-dashed border-gray-300 text-xs text-gray-500 hover:border-blue-400 hover:text-blue-600 hover:bg-blue-50 transition-colors flex items-center justify-center gap-1.5"
        @click="addItem"
      >
        <AppIcon icon="add" class="text-[14px]" />
        Add item
      </button>
    </template>
  </div>
</template>
