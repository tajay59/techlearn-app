<script setup lang="ts">
import type { AnyBlock } from '@/types/tutorial'
import ViewerProcedure from '@/components/viewer/blocks/ViewerProcedure.vue'

defineProps<{ block: AnyBlock; preview?: boolean }>()
</script>

<template>
  <ViewerProcedure :block="block" tutorial-id="" />
</template>
