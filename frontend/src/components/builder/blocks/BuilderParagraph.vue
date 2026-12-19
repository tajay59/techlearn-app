<script setup lang="ts">
import { computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import ViewerParagraph from '@/components/viewer/blocks/ViewerParagraph.vue'
import { declaredProps } from '@/utils/blockProps'

const props = defineProps<{ block: AnyBlock; preview: boolean }>()

// Spread into a new object so Vue tracks individual property accesses.
// v-bind="reactiveObj" only tracks the object reference, not its keys,
// so mutations via Object.assign (updateProp) wouldn't trigger re-renders.
const paragraphProps = computed(() => declaredProps(ViewerParagraph, props.block.props))
</script>

<template>
  <ViewerParagraph
    v-bind="paragraphProps"
    :bg-override="(block.style as any)?.backgroundColor || undefined"
  />
</template>
