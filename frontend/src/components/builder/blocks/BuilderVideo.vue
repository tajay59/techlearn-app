<script setup lang="ts">
import { computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import ViewerVideo from '@/components/viewer/blocks/ViewerVideo.vue'
import { declaredProps } from '@/utils/blockProps'

const props = defineProps<{ block: AnyBlock; preview: boolean }>()

const videoProps = computed(() => {
  const { source_type, embed_url, asset_id, ...rest } = props.block.props as Record<string, any>
  return declaredProps(ViewerVideo, {
    sourceType: source_type,
    embedUrl: embed_url,
    assetId: asset_id,
    ...rest,
  })
})
</script>

<template>
  <ViewerVideo
    v-bind="videoProps"
    :bg-override="(block.style as any)?.backgroundColor || undefined"
  />
</template>
