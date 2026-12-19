<script setup lang="ts">
import type { AnyBlock } from '@/types/tutorial'
import ViewerHtmlEmbed from '@/components/viewer/blocks/ViewerHtmlEmbed.vue'

defineProps<{ block: AnyBlock; preview: boolean }>()
</script>

<template>
  <ViewerHtmlEmbed
    :html="((block.props as any).html as string) || undefined"
    :css="((block.props as any).css as string) || undefined"
    :js="((block.props as any).js as string) || undefined"
    :height="((block.props as any).height as string) || undefined"
  />
</template>
