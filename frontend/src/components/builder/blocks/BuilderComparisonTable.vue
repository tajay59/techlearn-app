<script setup lang="ts">
import type { AnyBlock } from '@/types/tutorial'
import ViewerComparisonTable from '@/components/viewer/blocks/ViewerComparisonTable.vue'

defineProps<{ block: AnyBlock; preview?: boolean }>()
</script>

<template>
  <ViewerComparisonTable :block="block" />
</template>
