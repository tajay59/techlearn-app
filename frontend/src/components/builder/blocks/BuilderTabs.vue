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
const tabs = computed(() => p.value.tabs ?? [])
const tabStyle = computed(() => p.value.tab_style ?? 'underline')

const activeTab = ref<string | null>(tabs.value[0]?.id ?? null)
const showPicker = ref(false)

const activeTabObj = computed(() => tabs.value.find((t: any) => t.id === activeTab.value) ?? null)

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

function blocksForActiveTab(): AnyBlock[] {
  if (!activeTabObj.value) return []
  return (activeTabObj.value.blockIds as string[])
    .map((id: string) => props.block.children?.find((c: AnyBlock) => c.id === id))
    .filter(Boolean) as AnyBlock[]
}

function addBlock(type: string) {
  if (!activeTabObj.value) return
  showPicker.value = false
  builder.addChildBlock(props.block.id, activeTabObj.value.id, type, DEFAULT_PROPS[type] ?? {})
}

function removeChild(childId: string) {
  builder.removeChildBlock(props.block.id, childId)
}

function openDrawer(child: AnyBlock) {
  ui.showDrawer(child)
}
</script>

<template>
  <div class="overflow-hidden rounded-brand border border-b-border bg-b-card">
    <p v-if="!tabs.length" class="p-6 text-center font-sans text-[13.5px] text-b-muted">
      Open the settings drawer to add tabs
    </p>

    <template v-else>
      <div :class="tabStyle === 'pills' ? 'bg-b-surface2 px-2 pt-2' : 'border-b border-b-border'">
        <VTabs
          v-model="activeTab"
          color="primary"
          :density="tabStyle === 'pills' ? 'compact' : 'default'"
          :class="tabStyle === 'pills' ? 'rounded-brand' : ''"
        >
          <VTab
            v-for="t in tabs"
            :key="t.id"
            :value="t.id"
            :class="tabStyle === 'pills' ? 'rounded-brand' : ''"
            >{{ t.label || 'Tab' }}</VTab
          >
        </VTabs>
      </div>

      <VTabsWindow v-model="activeTab">
        <VTabsWindowItem v-for="t in tabs" :key="t.id" :value="t.id">
          <div class="space-y-3 p-4" :style="{ minHeight: p.min_height || '80px' }">
            <NestedBlock
              v-for="child in blocksForActiveTab()"
              :key="child.id"
              :child="child"
              :preview="preview"
              @edit="openDrawer(child)"
              @remove="removeChild(child.id)"
            />
            <p
              v-if="!blocksForActiveTab().length"
              class="py-6 text-center font-sans text-[13px] text-b-muted"
            >
              Add a block below
            </p>
            <!-- Every tab opened so far stays on the page, so only the open tab's menu may show. -->
            <AddBlockMenu
              v-if="!preview"
              :model-value="showPicker && activeTab === t.id"
              :types="ALLOWED_TYPES"
              @update:model-value="v => (showPicker = v)"
              @add="addBlock"
            />
          </div>
        </VTabsWindowItem>
      </VTabsWindow>
    </template>
  </div>
</template>
