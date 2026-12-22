<script setup lang="ts">
import type { AnyBlock } from '@/types/tutorial'
defineProps<{ block: AnyBlock; preview: boolean }>()
</script>

<template>
  <div class="flex flex-col items-center justify-center h-full gap-1 p-3">
    <p class="text-xs text-gray-500 font-medium">{{ (block.props as any).label || 'Value' }}</p>
    <p class="text-4xl font-bold text-gray-800">—</p>
    <p class="text-sm text-gray-400">{{ (block.props as any).unit || 'unit' }}</p>
    <p v-if="(block.props as any).topic" class="text-[10px] font-mono text-gray-300 mt-1">
      {{ (block.props as any).topic }}
    </p>
  </div>
</template>
