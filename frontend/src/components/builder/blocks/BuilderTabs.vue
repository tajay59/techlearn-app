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
const tabs = computed(() => p.value.tabs ?? [])
const tabStyle = computed(() => p.value.tab_style ?? 'underline')

const activeTab = ref<string | null>(tabs.value[0]?.id ?? null)
const hoveredId = ref<string | null>(null)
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
  <div class="rounded-2xl border border-gray-200 overflow-hidden">
    <!-- Empty state (no tabs configured) -->
    <div v-if="!tabs.length" class="p-6 text-center text-gray-400">
      <AppIcon icon="tab" class="text-3xl block mb-1 text-gray-300" />
      <span class="text-xs">Open the settings drawer to add tabs</span>
    </div>

    <template v-else>
      <!-- Tab bar (Vuetify) -->
      <div :class="tabStyle === 'pills' ? 'bg-gray-100 px-2 pt-2' : 'bg-gray-50'">
        <VTabs
          v-model="activeTab"
          color="primary"
          :density="tabStyle === 'pills' ? 'compact' : 'default'"
          :class="tabStyle === 'pills' ? 'rounded-xl' : ''"
        >
          <VTab
            v-for="t in tabs"
            :key="t.id"
            :value="t.id"
            :class="tabStyle === 'pills' ? 'rounded-lg' : ''"
            >{{ t.label || 'Tab' }}</VTab
          >
        </VTabs>
      </div>

      <!-- Tab panels -->
      <VTabsWindow v-model="activeTab">
        <VTabsWindowItem v-for="t in tabs" :key="t.id" :value="t.id">
          <div class="p-4 space-y-3" :style="{ minHeight: p.min_height || '80px' }">
            <!-- Blocks -->
            <div
              v-for="child in blocksForActiveTab()"
              :key="child.id"
              class="relative group"
              @mouseenter="hoveredId = child.id"
              @mouseleave="hoveredId = null"
            >
              <ViewerBlock :block="child" :tutorial-id="builder.tutorialId ?? ''" />

              <!-- Hover border -->
              <div
                v-show="hoveredId === child.id && !preview"
                class="absolute inset-0 rounded-lg border-2 border-blue-400 pointer-events-none"
              />
              <!-- Hover action buttons -->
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
              v-if="!blocksForActiveTab().length"
              class="border-2 border-dashed border-gray-200 rounded-xl py-8 text-center text-gray-400"
            >
              <AppIcon icon="add_box" class="text-3xl block mb-1 text-gray-300" />
              <span class="text-xs">Add a block below</span>
            </div>

            <!-- Add block button + picker -->
            <div v-if="!preview">
              <!-- Every tab opened so far stays on the page, so only the open tab's menu may show. -->
              <VMenu
                :model-value="showPicker && activeTab === t.id"
                :close-on-content-click="false"
                location="bottom start"
                @update:model-value="v => (showPicker = v)"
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
                  <div class="text-[11px] text-gray-500 font-semibold mb-2 px-1">
                    Choose block type
                  </div>
                  <div class="grid grid-cols-3 gap-1">
                    <button
                      v-for="bt in ALLOWED_TYPES"
                      :key="bt.type"
                      class="flex flex-col items-center gap-1 p-2 rounded-lg hover:bg-blue-50 hover:text-blue-700 text-gray-600 transition-colors"
                      @click="addBlock(bt.type)"
                    >
                      <AppIcon :icon="bt.icon" class="text-[18px]" />
                      <span class="text-[10px] font-medium leading-tight text-center">{{
                        bt.label
                      }}</span>
                    </button>
                  </div>
                </VCard>
              </VMenu>
            </div>
          </div>
        </VTabsWindowItem>
      </VTabsWindow>
    </template>
  </div>
</template>
