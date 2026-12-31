<script setup lang="ts">
// The blocks of a page as readers get them: on the tutorial's page, in a
// review and in the builder's preview, so that the three can't differ.
import { computed } from 'vue'
import type { AnyBlock, PageTree, TutorialTheme } from '@/types/tutorial'
import { safeCssValue } from '@/utils/safeCssValue'
import ViewerBlock from './ViewerBlock.vue'

const props = defineProps<{
  pageTree: PageTree
  theme?: TutorialTheme | null
  /** Empty where nothing is to be kept: answers and votes then stay on the page. */
  tutorialId: string
  as?: 'main' | 'div'
  /** Shown as on a phone this many pixels wide, whatever the window is */
  phone?: number
}>()

const blocks = computed(() =>
  ((props.pageTree.layout ?? []) as AnyBlock[])
    .filter(b => b.visible)
    .sort((a, b) => a.display_order - b.display_order),
)

// Whole class names, or Tailwind doesn't make them
const COL_SPAN: Record<number, string> = {
  1: 'md:col-span-1',
  2: 'md:col-span-2',
  3: 'md:col-span-3',
  4: 'md:col-span-4',
  5: 'md:col-span-5',
  6: 'md:col-span-6',
  7: 'md:col-span-7',
  8: 'md:col-span-8',
  9: 'md:col-span-9',
  10: 'md:col-span-10',
  11: 'md:col-span-11',
  12: 'md:col-span-12',
}
const width = (block: AnyBlock) =>
  props.phone ? '' : (COL_SPAN[Math.max(1, Math.min(12, block.grid.w))] ?? '')
</script>

<template>
  <component
    :is="as ?? 'main'"
    class="tutorial-canvas page-content mx-auto"
    :style="{
      maxWidth: phone ? `${phone}px` : (pageTree.canvas_max_width ?? '56rem'),
      '--tutorial-heading-font': safeCssValue(theme?.heading_font),
      '--tutorial-body-font': safeCssValue(theme?.body_font),
    }"
  >
    <div class="grid grid-cols-12 gap-x-4 gap-y-8">
      <div
        v-for="(block, index) in blocks"
        :key="block.id"
        :data-block-id="block.id"
        :data-order="index"
        class="col-span-12 scroll-mt-20 outline-none"
        :class="width(block)"
      >
        <ViewerBlock :block="block" :tutorial-id="tutorialId" />
      </div>
    </div>
  </component>
</template>
