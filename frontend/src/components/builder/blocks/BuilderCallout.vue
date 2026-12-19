<script setup lang="ts">
import { computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import ViewerCallout from '@/components/viewer/blocks/ViewerCallout.vue'
import { declaredProps } from '@/utils/blockProps'

const props = defineProps<{ block: AnyBlock; preview: boolean }>()

const calloutProps = computed(() => declaredProps(ViewerCallout, props.block.props))
</script>

<template>
  <ViewerCallout
    v-bind="calloutProps"
    :bg-override="(block.style as any)?.backgroundColor || undefined"
  />
</template>
