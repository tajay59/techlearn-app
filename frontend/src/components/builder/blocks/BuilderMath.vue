<script setup lang="ts">
import type { AnyBlock } from '@/types/tutorial'
import ViewerMath from '@/components/viewer/blocks/ViewerMath.vue'

defineProps<{ block: AnyBlock; preview: boolean }>()
</script>

<template>
  <ViewerMath
    :latex="((block.props as any).latex_source as string) || ''"
    :display-mode="(block.props as any).display_mode !== false"
    :caption="((block.props as any).caption as string) || undefined"
  />
</template>
