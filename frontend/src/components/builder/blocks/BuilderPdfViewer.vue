<script setup lang="ts">
import { computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import ViewerPdfViewer from '@/components/viewer/blocks/ViewerPdfViewer.vue'
import { declaredProps } from '@/utils/blockProps'

const props = defineProps<{ block: AnyBlock; preview: boolean }>()

const pdfProps = computed(() => {
  const p = props.block.props as any
  return declaredProps(ViewerPdfViewer, {
    ...p,
    assetId:       p.asset_id,
    initialPage:   p.initial_page,
    showToolbar:   p.show_toolbar,
    allowDownload: p.allow_download,
    fillContainer: p.fill_container,
  })
})
</script>

<template>
  <ViewerPdfViewer
    v-bind="pdfProps"
    :bg-override="(block.style as any)?.backgroundColor || undefined"
  />
</template>
