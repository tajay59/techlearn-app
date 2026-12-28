<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import { useBuilderUIStore } from '@/stores/builderUI'
import { blockDefaults } from '@/utils/blockDefaults'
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

function blocksForActiveTab(): AnyBlock[] {
  if (!activeTabObj.value) return []
  return (activeTabObj.value.blockIds as string[])
    .map((id: string) => props.block.children?.find((c: AnyBlock) => c.id === id))
    .filter(Boolean) as AnyBlock[]
}

function addBlock(type: string) {
  if (!activeTabObj.value) return
  showPicker.value = false
  builder.addChildBlock(props.block.id, activeTabObj.value.id, type, blockDefaults(type))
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
              @update:model-value="v => (showPicker = v)"
              @add="addBlock"
            />
          </div>
        </VTabsWindowItem>
      </VTabsWindow>
    </template>
  </div>
</template>
