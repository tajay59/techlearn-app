<script setup lang="ts">
import type { AnyBlock } from '@/types/tutorial'
import ViewerButton from '@/components/viewer/blocks/ViewerButton.vue'

defineProps<{ block: AnyBlock; preview: boolean }>()
</script>

<template>
  <ViewerButton :block="block" />
</template>
