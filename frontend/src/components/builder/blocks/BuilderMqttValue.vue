<script setup lang="ts">
import type { AnyBlock } from '@/types/tutorial'
defineProps<{ block: AnyBlock; preview: boolean }>()
</script>

<template>
  <div class="flex h-full flex-col items-center justify-center gap-1 p-4 font-sans">
    <p class="text-[13px] font-medium text-b-ink2">{{ (block.props as any).label || 'Value' }}</p>
    <p class="display text-[34px] font-semibold leading-none">
      —
      <span class="text-[15px] font-normal text-b-muted">{{
        (block.props as any).unit || 'unit'
      }}</span>
    </p>
    <p v-if="(block.props as any).topic" class="mt-1 font-mono text-[12px] text-b-muted">
      {{ (block.props as any).topic }}
    </p>
  </div>
</template>
