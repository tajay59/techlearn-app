<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { childBlocks } from '@/utils/childBlocks'
import ViewerBlock from '@/components/viewer/ViewerBlock.vue'

const props = defineProps<{
  block: AnyBlock
  tutorialId: string
}>()

const p = computed(() => props.block.props as Record<string, any>)
const items = computed<any[]>(() => p.value.items ?? [])

const openIds = ref<string[]>([])

onMounted(() => {
  openIds.value = Array.isArray(p.value.default_open) ? [...p.value.default_open] : []
})

const blocksIn = computed(() => childBlocks(props.block.children, items.value))

function alignStyle(item: any): string {
  if (item.align === 'center') return 'center'
  if (item.align === 'end') return 'flex-end'
  return 'flex-start'
}
</script>

<template>
  <div>
    <div
      v-if="!items.length"
      class="rounded-brand border border-dashed border-b-border py-8 text-center text-b-muted"
    >
      <AppIcon icon="expand" class="text-3xl block mb-1 text-b-faint" />
      <span class="text-xs">No accordion items configured</span>
    </div>

    <VExpansionPanels
      v-else
      v-model="openIds"
      flat
      class="overflow-hidden rounded-brand border border-b-border"
      :multiple="p.multiple !== false"
    >
      <VExpansionPanel v-for="(item, i) in items" :key="item.id" :value="item.id">
        <VExpansionPanelTitle>{{ item.title || 'Untitled' }}</VExpansionPanelTitle>
        <VExpansionPanelText>
          <div class="flex flex-col gap-4 py-1" :style="{ alignItems: alignStyle(item) }">
            <template v-if="blocksIn[i].length">
              <ViewerBlock
                v-for="child in blocksIn[i]"
                :key="child.id"
                :block="child"
                :tutorial-id="tutorialId"
              />
            </template>
            <div v-else class="py-4 w-full text-center text-b-muted">
              <span class="text-xs italic">No content in this item</span>
            </div>
          </div>
        </VExpansionPanelText>
      </VExpansionPanel>
    </VExpansionPanels>
  </div>
</template>

<style scoped>
:deep(.v-expansion-panel-title) {
  font-size: 15px;
  font-weight: 600;
}

/* On a phone Vuetify's 24px side padding, plus the 16px it takes off each
   closed panel, leaves tables and code in an open panel ~50px narrower than
   the page; halve it there. */
@media (max-width: 599.98px) {
  :deep(.v-expansion-panel-title),
  :deep(.v-expansion-panel-text__wrapper) {
    padding-inline: 12px;
  }
}
</style>
