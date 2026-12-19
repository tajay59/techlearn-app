<script setup lang="ts">
import { computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import type { TableProps } from '@/types/blocks'
import ViewerTable from '@/components/viewer/blocks/ViewerTable.vue'
import { declaredProps } from '@/utils/blockProps'

const props = defineProps<{ block: AnyBlock; preview: boolean }>()

// AnyBlock.props is a union of every block's props; this component only renders table blocks.
const tableProps = computed(() => declaredProps(ViewerTable, props.block.props) as TableProps)
</script>

<template>
  <ViewerTable
    v-bind="tableProps"
    :bg-override="(block.style as any)?.backgroundColor || undefined"
  />
</template>
