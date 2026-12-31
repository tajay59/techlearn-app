<script setup lang="ts">
import type { AnyBlock } from '@/types/tutorial'
import ViewerPoll from '@/components/viewer/blocks/ViewerPoll.vue'

defineProps<{ block: AnyBlock; preview: boolean }>()
</script>

<template>
  <!-- Without a tutorial ID nothing is loaded or saved -->
  <ViewerPoll :block="block" tutorial-id="" />
</template>
