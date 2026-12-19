<script setup lang="ts">
import { computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import ViewerHeading from '@/components/viewer/blocks/ViewerHeading.vue'
import { declaredProps } from '@/utils/blockProps'

const props = defineProps<{ block: AnyBlock; preview: boolean }>()

// Spread into a new object so Vue tracks individual property accesses.
// v-bind="reactiveObj" only tracks the object reference, not its keys,
// so mutations via Object.assign (updateProp) wouldn't trigger re-renders.
const headingProps = computed(() => declaredProps(ViewerHeading, props.block.props))
</script>

<template>
  <ViewerHeading
    v-bind="headingProps"
    :bg-override="(block.style as any)?.backgroundColor || undefined"
  />
</template>
