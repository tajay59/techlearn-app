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
    .filter((c: AnyBlock | undefined) => c && c.visible !== false) as AnyBlock[]
}

const alignStyle = computed(() => {
  const tab = tabs.value.find((t: any) => t.id === activeTab.value)
  if (!tab) return 'flex-start'
  if (tab.align === 'center') return 'center'
  if (tab.align === 'end') return 'flex-end'
  return 'flex-start'
})
</script>

<template>
  <div class="overflow-hidden rounded-brand border border-b-border bg-b-card">
    <!-- Empty state -->
    <div v-if="!tabs.length" class="px-5 py-8 text-center text-b-muted">
      <AppIcon icon="tab" class="text-3xl block mb-1 text-b-faint" />
      <span class="text-xs">No tabs configured</span>
    </div>

    <template v-else>
      <!-- Tab bar -->
      <div :class="['border-b border-b-border bg-b-surface', tabStyle === 'pills' ? 'p-1' : '']">
        <VTabs
          v-model="activeTab"
          :color="colour('primary')"
          :density="tabStyle === 'pills' ? 'compact' : 'default'"
          :hide-slider="tabStyle === 'boxed'"
          :class="[tabStyle === 'pills' ? 'rounded-brand' : '']"
        >
          <VTab
            v-for="t in tabs"
            :key="t.id"
            :value="t.id"
            :class="{ 'rounded-brand': tabStyle === 'pills', 'boxed-tab': tabStyle === 'boxed' }"
            >{{ t.label || 'Tab' }}</VTab
          >
        </VTabs>
      </div>

      <!-- Tab panels -->
      <VTabsWindow v-model="activeTab">
        <VTabsWindowItem v-for="t in tabs" :key="t.id" :value="t.id">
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
            <div v-else class="py-8 w-full text-center text-b-muted">
              <AppIcon icon="tab" class="text-3xl block mb-1 text-b-faint" />
              <span class="text-xs">No content in this tab</span>
            </div>
          </div>
        </VTabsWindowItem>
      </VTabsWindow>
    </template>
  </div>
</template>

<style scoped>
/* "Boxed": the open tab is a box that joins the panel under it, instead of a
   line under its name. */
.boxed-tab {
  margin-bottom: -1px;
  border: 1px solid transparent;
  border-bottom: 0;
  border-radius: var(--brand-radius) var(--brand-radius) 0 0;
}
.boxed-tab.v-tab--selected {
  border-color: var(--b-border);
  background: var(--b-card);
}
</style>
