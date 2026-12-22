<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useThemeColour } from '@/composables/useThemeColour'
import ViewerBlock from '@/components/viewer/ViewerBlock.vue'

const props = defineProps<{
  block: AnyBlock
  tutorialId: string
}>()

const p = computed(() => props.block.props as Record<string, any>)
const colour = useThemeColour()
const tabs = computed(() => p.value.tabs ?? [])
const tabStyle = computed(() => p.value.tab_style ?? 'underline')

const activeTab = ref<string | null>(null)

onMounted(() => {
  const dt = p.value.default_tab
  if (dt != null && dt < tabs.value.length) {
    activeTab.value = tabs.value[dt]?.id ?? tabs.value[0]?.id ?? null
  } else {
    activeTab.value = tabs.value[0]?.id ?? null
  }
})

function blocksForTab(tabId: string): AnyBlock[] {
  const tab = tabs.value.find((t: any) => t.id === tabId)
  if (!tab) return []
  return (tab.blockIds as string[])
    .map((id: string) => props.block.children?.find((c: AnyBlock) => c.id === id))
    .filter(Boolean) as AnyBlock[]
}

const alignStyle = computed(() => {
  const tab = tabs.value.find((t: any) => t.id === activeTab.value)
  if (!tab) return 'flex-start'
  if (tab.align === 'center') return 'center'
  if (tab.align === 'end') return 'flex-end'
  return 'flex-start'
})

// Vuetify VTabs color + variant based on tab_style
</script>

<template>
  <div class="rounded-2xl border border-gray-200 overflow-hidden">

    <!-- Empty state -->
    <div v-if="!tabs.length" class="px-5 py-8 text-center text-gray-600">
      <AppIcon icon="tab" class="text-3xl block mb-1 text-gray-300" />
      <span class="text-xs">No tabs configured</span>
    </div>

    <template v-else>
      <!-- Tab bar -->
      <div :class="tabStyle === 'pills' ? 'bg-gray-100 px-2 pt-2' : 'bg-gray-50'">
        <VTabs
          v-model="activeTab"
          :color="colour('primary')"
          :density="tabStyle === 'pills' ? 'compact' : 'default'"
          :class="[
            tabStyle === 'pills' ? 'rounded-xl' : '',
            tabStyle === 'boxed' ? 'border-b border-gray-200' : '',
          ]"
        >
          <VTab
            v-for="t in tabs"
            :key="t.id"
            :value="t.id"
            :class="tabStyle === 'pills' ? 'rounded-lg' : ''"
          >{{ t.label || 'Tab' }}</VTab>
        </VTabs>
      </div>

      <!-- Tab panels -->
      <VTabsWindow v-model="activeTab">
        <VTabsWindowItem
          v-for="t in tabs"
          :key="t.id"
          :value="t.id"
        >
          <div
            class="p-5 flex flex-col gap-4"
            :style="{ alignItems: alignStyle, minHeight: p.min_height || undefined }"
          >
            <template v-if="blocksForTab(t.id).length">
              <ViewerBlock
                v-for="child in blocksForTab(t.id)"
                :key="child.id"
                :block="child"
                :tutorial-id="tutorialId"
              />
            </template>
            <div v-else class="py-8 w-full text-center text-gray-600">
              <AppIcon icon="tab" class="text-3xl block mb-1 text-gray-300" />
              <span class="text-xs">No content in this tab</span>
            </div>
          </div>
        </VTabsWindowItem>
      </VTabsWindow>
    </template>

  </div>
</template>
