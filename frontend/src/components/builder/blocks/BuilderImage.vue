<script setup lang="ts">
import { computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import ViewerImage from '@/components/viewer/blocks/ViewerImage.vue'
import { declaredProps } from '@/utils/blockProps'

const props = defineProps<{ block: AnyBlock; preview: boolean }>()

const imageProps = computed(() => {
  const { asset_id, ...rest } = props.block.props as Record<string, any>
  return declaredProps(ViewerImage, { assetId: asset_id, ...rest })
})
</script>

<template>
  <ViewerImage
    v-bind="imageProps"
    :bg-override="(block.style as any)?.backgroundColor || undefined"
  />
</template>
