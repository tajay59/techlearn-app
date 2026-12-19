<script setup lang="ts">
import type { AnyBlock } from '@/types/tutorial'
import ViewerFlashcardDeck from '@/components/viewer/blocks/ViewerFlashcardDeck.vue'

defineProps<{ block: AnyBlock; preview?: boolean }>()
</script>

<template>
  <ViewerFlashcardDeck :block="block" tutorial-id="" />
</template>
