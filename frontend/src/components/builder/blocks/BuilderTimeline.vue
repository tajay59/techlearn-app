<script setup lang="ts">
import type { AnyBlock } from '@/types/tutorial'
import ViewerTimeline from '@/components/viewer/blocks/ViewerTimeline.vue'

defineProps<{ block: AnyBlock; preview: boolean }>()
</script>

<template>
  <ViewerTimeline :block="block" />
</template>
