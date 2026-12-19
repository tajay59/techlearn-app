<script setup lang="ts">
import type { AnyBlock } from '@/types/tutorial'
import ViewerPoll from '@/components/viewer/blocks/ViewerPoll.vue'

defineProps<{ block: AnyBlock; preview: boolean }>()
</script>

<template>
  <ViewerPoll
    :question="((block.props as any).question as string) || undefined"
    :options="((block.props as any).options as string[]) || []"
    :multiple="!!(block.props as any).multiple"
    :show-results-after="(block.props as any).show_results_after !== false"
  />
</template>
