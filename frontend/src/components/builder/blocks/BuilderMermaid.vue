<script setup lang="ts">
import type { AnyBlock } from '@/types/tutorial'
import ViewerMermaid from '@/components/viewer/blocks/ViewerMermaid.vue'

const props = defineProps<{ block: AnyBlock; preview: boolean }>()
const p = props.block.props as Record<string, any>
</script>

<template>
  <ViewerMermaid
    :source="(p.diagram_source as string) || ''"
    :block-id="block.id"
    :caption="(p.caption as string) || undefined"
    :theme="p.theme"
  />
</template>
