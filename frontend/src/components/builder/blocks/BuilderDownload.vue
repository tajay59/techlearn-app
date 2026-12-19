<script setup lang="ts">
import { computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import ViewerDownload from '@/components/viewer/blocks/ViewerDownload.vue'
import { declaredProps } from '@/utils/blockProps'

const props = defineProps<{ block: AnyBlock; preview: boolean }>()

const downloadProps = computed(() => {
  const p = props.block.props as any
  return declaredProps(ViewerDownload, {
    ...p,
    assetId: p.asset_id,
  })
})
</script>

<template>
  <ViewerDownload
    v-bind="downloadProps"
    :bg-override="(block.style as any)?.backgroundColor || undefined"
  />
</template>
