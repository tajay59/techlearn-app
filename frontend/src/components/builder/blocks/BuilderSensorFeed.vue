<script setup lang="ts">
import type { AnyBlock } from '@/types/tutorial'
defineProps<{ block: AnyBlock; preview: boolean }>()
</script>

<template>
  <div class="h-full p-4 font-sans">
    <p class="text-[13px] font-semibold text-b-ink">Sensor Feed</p>
    <ul class="mt-2 divide-y divide-b-border border-y border-b-border">
      <li
        v-for="(topic, i) in (((block.props as any).topics as string[]) ?? []).slice(0, 4)"
        :key="i"
        class="flex items-center gap-3 py-2 font-mono text-[12.5px]"
      >
        <span class="truncate text-b-ink2">{{ topic }}</span>
        <span class="ml-auto text-b-muted">—</span>
      </li>
      <li
        v-if="!((block.props as any).topics as string[])?.length"
        class="py-3 text-[13px] text-b-muted"
      >
        No topics configured
      </li>
    </ul>
  </div>
</template>
