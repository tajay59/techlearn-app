<script setup lang="ts">
import type { AnyBlock } from '@/types/tutorial'
defineProps<{ block: AnyBlock; preview: boolean }>()
</script>

<template>
  <div class="flex flex-col h-full p-3 gap-2">
    <div class="flex items-center gap-2 shrink-0">
      <AppIcon icon="sensors" class="text-[16px] text-green-500" />
      <span class="text-xs font-semibold text-gray-700">Sensor Feed</span>
    </div>
    <div class="flex-1 space-y-1.5">
      <div
        v-for="(topic, i) in (((block.props as any).topics as string[]) ?? []).slice(0, 4)"
        :key="i"
        class="flex items-center gap-2 px-2 py-1.5 rounded-lg bg-gray-50 border border-gray-100"
      >
        <AppIcon icon="sensors" class="text-[13px] text-green-400" />
        <span class="text-[10px] font-mono text-gray-600 truncate">{{ topic }}</span>
        <span class="ml-auto text-[10px] text-gray-400">—</span>
      </div>
      <p
        v-if="!((block.props as any).topics as string[])?.length"
        class="text-xs text-gray-400 italic"
      >
        No topics configured
      </p>
    </div>
  </div>
</template>
