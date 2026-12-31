<script setup lang="ts">
import type { AnyBlock } from '@/types/tutorial'
import ViewerButton from '@/components/viewer/blocks/ViewerButton.vue'

defineProps<{ block: AnyBlock; preview: boolean }>()
</script>

<template>
  <!-- It leads nowhere while the page is edited; a click selects the block -->
  <div :inert="!preview">
    <ViewerButton :block="block" />
  </div>
</template>
